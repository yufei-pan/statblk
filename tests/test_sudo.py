"""--sudo through the real main() and the real multiCMD, with stand-ins for sudo, smartctl and lsblk that log how they
were run: a run signs in once (one `sudo -v`), for the smartctl commands only, which start in one call, all at once.
1.67 made one call, so one `sudo -v`, for each command: lsblk, then each disk's smartctl (on macOS diskutil and mount
too): with a password sudo and no terminal each sign-in failed, and each could count as a failed login (the deferral
of commit 0ef3ab6)."""
import os
import re
import shlex
import signal
import stat
import threading
import time

import pytest

import statblk
from fakes import MACOS26_DEV, MACOS26_DISKUTIL, MACOS26_MOUNT, FakeCmdResult, make_sysfs_block, redirect_sys_class_block

DISKS = ["/dev/sda", "/dev/sdb", "/dev/sdc"]


def _script(path, text):
    path.write_text("#!/bin/sh\n" + text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return str(path)


def _stand_ins(monkeypatch, tmp_path, sign_in="", smartctl=""):
    """sudo, smartctl and lsblk stand-ins first on PATH, and --sudo as a user; returns sudo's log, one line a call.
    sign_in runs in `sudo -v` before it signs in; smartctl in each smartctl before it answers PASSED ($disk: its disk)."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "sudo.log"
    log.write_text("")
    # with no terminal multiCMD runs `sudo -v`, then `sudo CMD`; on one, `sudo -v` (or `sudo -n -v`), then `sudo -n CMD`; and
    # once `sudo -V`, which signs nobody in and is not logged here
    sudo = _script(bin_dir / "sudo", f'[ "$1" = -V ] && exec echo Sudo version 1.9.17p2\necho "$*" >> {log}\n[ "$1" = -n ] && shift\n'
                                     f'if [ "$1" = -v ]; then {sign_in}\nexit 0; fi\nexec "$@"\n')
    smartctl_path = _script(bin_dir / "smartctl", f'disk=$4\n{smartctl}\n'
                                                  'echo "SMART overall-health self-assessment test result: PASSED"\n')
    _script(bin_dir / "lsblk", 'echo \'NAME="/dev/sda" SIZE="1000" SERIAL="S-A"\'\n')
    monkeypatch.setenv("PATH", str(bin_dir) + os.pathsep + os.environ.get("PATH", ""))
    monkeypatch.setattr(statblk.multiCMD, "SUDO_PATH", sudo)
    monkeypatch.setattr(statblk.multiCMD, "USE_SUDO", statblk.multiCMD.USE_SUDO)  # put back after the test
    monkeypatch.setattr(statblk.os, "geteuid", lambda: 1000, raising=False)  # as a user: root needs no sudo (3.6's CI job)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", smartctl_path)
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than: set())
    return log


def _main(monkeypatch, capsys, argv, log):
    """main() with --sudo and argv: (exit, the rows of the tables, what sudo was asked: each call's arguments)."""
    tables = []
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda rows, **k: tables.append(rows) or "T")
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "--sudo"] + argv)
    code = statblk.main() or 0
    capsys.readouterr()
    asked = [line.split() for line in log.read_text().splitlines()]
    return code, [row for table in tables for row in table[1:]], asked


class _WatchTime:
    """statblk.time for a watch run of `refreshes` refreshes: the sleep after the last one raises KeyboardInterrupt (main()
    ends there with 130), the others sleep as asked; everything else is the time module's."""

    def __init__(self, refreshes):
        self.left = refreshes

    def sleep(self, seconds):
        self.left -= 1
        if self.left <= 0:
            raise KeyboardInterrupt()
        time.sleep(seconds)

    def __getattr__(self, name):
        return getattr(time, name)


def _sudo_run(monkeypatch, capsys, tmp_path, argv, devices=("/dev/sda", "/dev/sda1", "/dev/sdb", "/dev/sdc", "/dev/loop0"),
              sign_in="", smartctl="", size_sectors=8, refreshes=None):
    """Linux: three disks (sda with a partition) and a loop device; main() with --sudo and argv (a watch run, with
    -w in argv, ends after `refreshes` refreshes)."""
    log = _stand_ins(monkeypatch, tmp_path, sign_in, smartctl)
    for name in ("sda", "sdb", "sdc"):
        make_sysfs_block(tmp_path, name, size_sectors=size_sectors)
    if refreshes:
        monkeypatch.setattr(statblk, "time", _WatchTime(refreshes))
    make_sysfs_block(tmp_path, "loop0", size_sectors=8, with_device=False)
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "IS_DARWIN", False)
    monkeypatch.setattr(statblk, "get_blocks", lambda: list(devices))
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: {"/dev/sda1": "/dev/sda"}.get(p, p))
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: {})
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda p: iter(lambda: (0, 0), None))
    return _main(monkeypatch, capsys, argv, log)


def _signs_ins(asked):
    return [args for args in asked if "-v" in args[:2]]


def _ran(asked):
    """The commands sudo ran: each without sudo's own -n."""
    return [os.path.basename(args[1 if args[0] == "-n" else 0]) + " " + args[-1] for args in asked if "-v" not in args[:2]]


def test_sudo_signs_in_once_for_every_smartctl_and_lsblk_runs_without_it(monkeypatch, capsys, tmp_path):
    code, rows, asked = _sudo_run(monkeypatch, capsys, tmp_path, ["-o", "NAME,SMART,SERIAL"])
    assert len(_signs_ins(asked)) == 1, asked  # 1.67: one for lsblk and one for each of the three disks
    assert sorted(_ran(asked)) == ["smartctl /dev/sda", "smartctl /dev/sdb", "smartctl /dev/sdc"]  # no lsblk
    assert rows == [["loop0", "", ""], ["sda", "OK", "S-A"], ["sda1", "OK", "S-A"], ["sdb", "OK", ""], ["sdc", "OK", ""]]
    assert code == 0


@pytest.mark.parametrize("argv, devices", [
    (["-x", "SMART"], DISKS),  # lsblk runs (FSTYPE, UUID, MODEL, SERIAL), no smartctl
    (["-o", "NAME,SMART,FSTYPE"], ["/dev/loop0"]),  # no disk with SMART
    # the rows shown have no disk with SMART: the disks' rows are dropped before their SMART is read (1.71 started a
    # smartctl on each, under sudo)
    (["-o", "NAME,SMART", "-D", "loop0"], DISKS + ["/dev/loop0"]),
], ids=["-x SMART", "no disk with SMART", "a -D pattern that shows no disk with SMART"])
def test_no_sudo_when_no_smartctl_runs(monkeypatch, capsys, tmp_path, argv, devices):
    code, rows, asked = _sudo_run(monkeypatch, capsys, tmp_path, argv, devices=devices)
    assert asked == []  # 1.67: sudo -v and sudo lsblk
    assert rows and code == 0


@pytest.mark.parametrize("argv, size_sectors", [
    (["-v"], 8),  # -v with no pattern keeps no row
    (["-A"], 8),  # the stand-in's throughput is 0: every disk is idle
    ([], 0),  # every disk reads size 0, as an empty card reader does: hidden by default
], ids=["-v", "-A, every disk idle", "every disk of size 0"])
def test_no_sudo_when_every_row_is_dropped_on_what_is_in_hand_before_the_starts(monkeypatch, capsys, tmp_path, argv,
                                                                                  size_sectors):
    # these rows are dropped on what is known before the starts (-v with no pattern: nothing is read; the other two: a
    # value from sysfs, no wait), so no disk is read: no smartctl, and no sign-in either (1.72 as first built signed in,
    # started one on each disk and waited for them, then showed nothing)
    code, rows, asked = _sudo_run(monkeypatch, capsys, tmp_path, ["-o", "NAME,SMART"] + argv, devices=DISKS,
                                  size_sectors=size_sectors)
    assert asked == [] and rows == [] and code == 0


def test_watch_mode_signs_in_for_the_first_refresh_only_when_every_disk_is_idle(monkeypatch, capsys, tmp_path):
    # `-w` turns -A on from the second refresh, and these disks are idle (throughput 0): the first refresh shows them,
    # reads each disk's SMART and signs in once; the next two show nothing, so they start nothing and sign in for nothing
    # (1.72 as first built: one sign-in and one smartctl on each disk, every refresh)
    code, rows, asked = _sudo_run(monkeypatch, capsys, tmp_path, ["-w", "0.01", "-o", "NAME,SMART"], devices=DISKS,
                                  refreshes=3)
    assert rows == [["sda", "OK"], ["sdb", "OK"], ["sdc", "OK"]]  # the first refresh's
    assert len(_signs_ins(asked)) == 1 and sorted(_ran(asked)) == [f"smartctl {d}" for d in DISKS], asked
    assert code == 130


def test_every_smartctl_runs_at_once(monkeypatch, capsys, tmp_path):
    # Each smartctl answers only once all three have started (up to 10 s): one at a time, the first never would, and
    # its disk would read TIMEOUT at the 2 s timeout.
    started = tmp_path / "started"
    started.mkdir()
    wait = (f'touch {started}/$(basename $disk)\nn=0\n'
            f'while [ "$(ls {started} | wc -l)" -lt 3 ] && [ $n -lt 100 ]; do sleep 0.1; n=$((n+1)); done')
    code, rows, asked = _sudo_run(monkeypatch, capsys, tmp_path, ["-o", "NAME,SMART"], devices=DISKS, smartctl=wait)
    assert rows == [["sda", "OK"], ["sdb", "OK"], ["sdc", "OK"]]
    assert len(_signs_ins(asked)) == 1


def test_the_timeout_starts_once_sudo_has_signed_in(monkeypatch, capsys, tmp_path):
    # A password typed at sudo -v's prompt takes longer than --timeout: the smartctl commands still get all of it. Each
    # takes 0.5 s, so a deadline that started before the sign-in (1.67's order) is over when they are joined, with them
    # still running: every disk reads TIMEOUT. With the clock started after it they finish within the 1 s: OK.
    code, rows, asked = _sudo_run(monkeypatch, capsys, tmp_path, ["-o", "NAME,SMART", "-t", "1"], devices=DISKS,
                                  sign_in="sleep 1.5", smartctl="sleep 0.5")
    assert rows == [["sda", "OK"], ["sdb", "OK"], ["sdc", "OK"]]
    assert code == 0 and len(_signs_ins(asked)) == 1


def test_lsblk_starts_before_the_sign_in_and_still_answers_after_a_slow_one(monkeypatch, capsys, tmp_path):
    # 1.69 starts lsblk before the smartctl commands (their starts wait in line for file descriptors), so before
    # `sudo -v` signs in, which takes longer than --timeout here: lsblk needs no sudo and is not held by it, and
    # its SERIAL is read; the smartctl commands still get all of --timeout once signed in.
    code, rows, asked = _sudo_run(monkeypatch, capsys, tmp_path, ["-o", "NAME,SMART,SERIAL", "-t", "1"], devices=DISKS,
                                  sign_in="sleep 1.5", smartctl="sleep 0.5")
    assert rows == [["sda", "OK", "S-A"], ["sdb", "OK", ""], ["sdc", "OK", ""]]
    assert code == 0 and len(_signs_ins(asked)) == 1 and sorted(_ran(asked)) == [f"smartctl {d}" for d in DISKS]


def test_get_drives_info_starts_the_smartctl_commands_in_one_call_with_sudo_left_to_set_sudo(monkeypatch, tmp_path):
    # The library: one run_commands call for every disk's smartctl, none stuck, with use_sudo as set_sudo left it (not
    # given); lsblk through run_command, with use_sudo=False.
    for name in ("sda", "sdb"):
        make_sysfs_block(tmp_path, name, size_sectors=8)
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "IS_DARWIN", False)
    monkeypatch.setattr(statblk, "get_blocks", lambda: ["/dev/sda", "/dev/sda1", "/dev/sda2", "/dev/sdb"])
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p.rstrip("0123456789"))
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: {})
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than: set())
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda p: iter(lambda: (0, 0), None))
    calls = []

    def run_command(command, **kwargs):
        calls.append(("run_command", [command], kwargs))
        return FakeCmdResult(['NAME="/dev/sda" SERIAL="S-A"'])

    def run_commands(commands, **kwargs):
        calls.append(("run_commands", list(commands), kwargs))
        return [FakeCmdResult(["SMART overall-health self-assessment test result: PASSED"]) for _ in commands]

    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk.multiCMD, "run_commands", run_commands)
    rows = statblk.get_drives_info(output="NAME,SMART,SERIAL", timeout=2)
    assert rows[1:] == [["sda", "OK", "S-A"], ["sda1", "OK", "S-A"], ["sda2", "OK", "S-A"], ["sdb", "OK", ""]]
    smart = [call for call in calls if call[0] == "run_commands"]
    assert [call[1] for call in smart] == [["/usr/sbin/smartctl -n standby -H /dev/sda",
                                            "/usr/sbin/smartctl -n standby -H /dev/sdb"]]
    assert "use_sudo" not in smart[0][2] and smart[0][2]["max_threads"] == 0 and not smart[0][2]["wait_for_return"]
    assert [(call[1][0].split()[0], call[2]["use_sudo"]) for call in calls if call[0] == "run_command"] == [("lsblk", False)]


def test_mac_sudo_signs_in_once_for_smartctl_and_diskutil_and_mount_run_without_it(monkeypatch, capsys, tmp_path):
    # The test Mac's own diskutil and mount output (tests/macos26.txt) from stand-ins; its whole disks get a smartctl, one after
    # the other: disk0 and the APFS containers on it are one SSD, and a second smartctl on it fails, as this one does.
    one_at_a_time = (f'mkdir {tmp_path}/ssd || {{ echo "Smartctl open device: $disk failed: IOCreatePlugInInterfaceForService failed"\n'
                     f'exit 2\n}}\nsleep 0.1\nrmdir {tmp_path}/ssd\n')
    log = _stand_ins(monkeypatch, tmp_path, smartctl=one_at_a_time)
    capture = tmp_path / "capture"
    capture.mkdir()
    (capture / "diskutil").write_text("\n".join(MACOS26_DISKUTIL) + "\n")
    (capture / "mount").write_text("\n".join(MACOS26_MOUNT) + "\n")
    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    monkeypatch.setattr(statblk, "DISKUTIL_PATH", _script(tmp_path / "bin" / "diskutil", f"cat {capture}/diskutil\n"))
    monkeypatch.setattr(statblk, "MOUNT_PATH", _script(tmp_path / "bin" / "mount", f"cat {capture}/mount\n"))
    monkeypatch.setattr(statblk, "get_blocks", lambda: list(MACOS26_DEV))
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p in MACOS26_DEV)
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: (1000, 350, 650))
    code, rows, asked = _main(monkeypatch, capsys, ["-t", "30", "-o", "NAME,SMART,MODEL"], log)  # (30: they share it)
    disks = [device for device in MACOS26_DEV if re.fullmatch(r"/dev/disk\d+", device)]  # disk0 to disk3
    assert len(_signs_ins(asked)) == 1, asked
    assert sorted(_ran(asked)) == sorted("smartctl " + disk for disk in disks)  # no diskutil, no mount
    assert all(row[1] == "OK" for row in rows) and any(row[2] for row in rows)  # MODEL from diskutil
    assert code == 0


# The real multiCMD at the refresh's deadline (stand-ins, as above).

def test_smartctl_that_hangs_reads_timeout_for_every_disk_and_check_exits_1(monkeypatch, capsys, tmp_path):
    # multiCMD stops each at --timeout (return code 124) or it is still running when its row is read: either way
    # TIMEOUT, whichever of the disks' rows the loop reached first (1.68 read some of the stopped ones UNKNOWN).
    code, rows, asked = _sudo_run(monkeypatch, capsys, tmp_path, ["--check", "-o", "NAME,SMART", "-t", "0.5"],
                                  devices=DISKS, smartctl="sleep 30")
    assert [row[:2] for row in rows] == [["sda", "TIMEOUT"], ["sdb", "TIMEOUT"], ["sdc", "TIMEOUT"]]  # --check adds a column
    assert code == 1


def test_stop_late_smartctl_stops_a_start_that_waits_and_leaves_a_running_one(tmp_path):
    # max_threads=1: the second command waits its turn (start_time None) while the first runs; a stopped one is skipped
    # when its turn comes, never started: return code None. (A start that waits for a file descriptor is skipped the same.)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    sleeper = _script(bin_dir / "smartctl", "exec sleep 30\n")
    first, queued = statblk.multiCMD.run_commands([sleeper, sleeper], timeout=0, max_threads=1, quiet=True,
                                                  wait_for_return=False, return_object=True)
    try:
        for _ in range(100):  # up to 10 s for the first to start
            if first.start_time is not None:
                break
            first.thread.join(0.1)
        assert first.start_time is not None and queued.start_time is None
        statblk.stop_late_smartctl({"/dev/sda": first, "/dev/sdb": queued, "/dev/sdc": None}, first.start_time + 1)
        assert queued.stop and not first.stop
    finally:
        first.stop = True  # the running one: multiCMD kills it, and the queued one's turn comes
    first.thread.join(10)
    queued.thread.join(10)
    assert not first.thread.is_alive() and not queued.thread.is_alive()
    assert queued.start_time is None and queued.returncode is None


# A smartctl that cannot be stopped, under --sudo: sudo runs it as its own child (fork: the stand-in above ends in
# `exec "$@"`, which makes the smartctl statblk's direct child), and once sudo is killed it is an orphan.
# disks no host has, with this process's id in the name, so that no smartctl of another process (cron, another run of this
# test on the host) is on them: the check for a stuck smartctl looks at every process
STUCK_DISKS = ["/dev/statblktest%d-%s" % (os.getpid(), name) for name in "abc"]
FORKING_SUDO = ('[ "$1" = -V ] && exit 0\necho "sudo $$ $*" >> {log}\n[ "$1" = -n ] && shift\n[ "$1" = -v ] && exit 0\nsleep {delay}\n"$@" &\n'
                'wait $!\n')


def _signals_reach_nothing(proc, pgid, sig):
    """multiCMD's _send for a smartctl in uninterruptible I/O: nothing it sends is acted on, sudo's too."""


def _signals_reach_sudo_only(proc, pgid, sig):
    """multiCMD's _send for a sudo that started the command in a session of its own (use_pty), as a signal of the
    process group reaches only sudo: sudo dies, and the smartctl, which no signal reaches, runs on as an orphan."""
    try:
        if proc.poll() is None:
            proc.send_signal(sig)
    except OSError:
        pass


def _stuck_disks_under_sudo(monkeypatch, tmp_path, signals, wait="sleep 30", sudo_delay=0):
    """STUCK_DISKS as three hardware disks, each with a stand-in smartctl that logs `disk pid` to the first file returned
    and then runs `wait`, under a sudo that logs its own pid (and arguments) to the second, takes sudo_delay seconds,
    and runs the smartctl as its own child; signals is multiCMD's _send. A smartctl stays a shell with a `sleep` child, as
    a smartctl is a process of its own (comm "smartctl")."""
    log, sudo_log = tmp_path / "log", tmp_path / "sudo.log"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    sudo = _script(bin_dir / "sudo", FORKING_SUDO.format(log=shlex.quote(str(sudo_log)), delay=sudo_delay))
    smartctl = _script(bin_dir / "smartctl", f'echo "$4 $$" >> {shlex.quote(str(log))}\n{wait}\n'
                                             'echo "SMART overall-health self-assessment test result: PASSED"\n')
    for name in (os.path.basename(disk) for disk in STUCK_DISKS):
        make_sysfs_block(tmp_path, name, size_sectors=8)
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk.multiCMD, "SUDO_PATH", sudo)
    monkeypatch.setattr(statblk.multiCMD, "USE_SUDO", True)
    monkeypatch.setattr(statblk.multiCMD, "_send", signals)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", smartctl)
    monkeypatch.setattr(statblk, "IS_DARWIN", False)
    monkeypatch.setattr(statblk, "get_blocks", lambda: list(STUCK_DISKS))
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p)
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: {})
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda p: iter(lambda: (0, 0), None))
    return log, sudo_log


def _kill_what_ran(log, sudo_log):
    """Kill every stand-in the run started: each sudo leads its process group (multiCMD starts it so), and the smartctl and
    its `sleep` are in it; an orphan is killed by its own pid."""
    for line in sudo_log.read_text().splitlines() if sudo_log.exists() else []:
        try:
            os.killpg(int(line.split()[1]), signal.SIGKILL)
        except OSError:
            pass
    for disk, pid in [line.split() for line in log.read_text().splitlines()] if log.exists() else []:
        try:
            os.kill(int(pid), signal.SIGKILL)
        except OSError:
            pass


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="the check for a stuck smartctl reads /proc, which this system has not")
@pytest.mark.parametrize("signals", [_signals_reach_nothing, _signals_reach_sudo_only],
                         ids=["no signal reaches it", "sudo is killed and leaves it an orphan"])
def test_a_stuck_smartctl_under_sudo_gets_no_new_one(monkeypatch, tmp_path, signals):
    # `-w -t 3 --sudo` on three disks whose smartctl never answers and cannot be stopped. First two refreshes with -M,
    # where no disk is mounted: no row, so no smartctl and no sudo at all (1.70 started one each a refresh, and 1.71
    # stopped them at the end and waited 2.5 s). Then two refreshes that show the rows: the first starts one each and
    # reads TIMEOUT after its 3 s; the next, once each is older than --timeout (polled here, so that sudo's start of the
    # smartctl is not in question: the test below is the case where it is), finds them, under sudo or orphaned, and
    # starts none: TIMEOUT at once. One smartctl per disk over the run.
    log, sudo_log = _stuck_disks_under_sudo(monkeypatch, tmp_path, signals)
    rows = []
    try:
        for _ in range(2):
            assert statblk.get_drives_info(output="NAME,SMART", mounted_only=True, timeout=3)[1:] == []
        assert not log.exists() and not sudo_log.exists()  # no smartctl, no sudo (not even `sudo -v`)
        rows.append(statblk.get_drives_info(output="NAME,SMART", timeout=3))
        # up to 30 s, polled: a stand-in is about 3 s old, as old as --timeout, when the refresh that started it returns, so
        # a poll or two is all a quiet run needs; 30 s, ten times --timeout, is for a host where it lags (16 of 16 runs
        # at 1/16 of a CPU passed with it)
        for _ in range(600):
            old = set(STUCK_DISKS) <= statblk.find_stuck_smartctl(3)
            if old:
                break
            time.sleep(0.05)
        assert old, "the stand-ins were not all running and older than --timeout within 30 s: this run proves nothing"
        rows.append(statblk.get_drives_info(output="NAME,SMART", timeout=3))
        started = [line.split() for line in log.read_text().splitlines()]
        assert sorted(disk for disk, pid in started) == STUCK_DISKS  # one each, over the four refreshes
        cells = {os.path.basename(disk): "TIMEOUT" for disk in STUCK_DISKS}
        assert [{row[0]: row[1] for row in table[1:]} for table in rows] == [cells, cells]
        for disk, pid in started:  # the premise: nothing stopped them
            os.kill(int(pid), 0)
    finally:
        _kill_what_ran(log, sudo_log)


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="the check for a stuck smartctl reads /proc, which this system has not")
def test_with_a_sudo_slower_than_the_refreshes_a_stuck_disk_has_two_smartctl_at_most(monkeypatch, tmp_path):
    # Refreshes that come faster than sudo starts smartctl (`-w` short, a sudo that takes a moment to sign a command in):
    # sudo takes 1 s before it starts the smartctl, so when the second refresh looks, right after the first has given up
    # at its 2 s, the first's smartctl is 1 s old, not older than --timeout, and the disk gets a second one beside it
    # (1.70 did the same, by the same age check at -t 2; 1.71 kept it to one, with its record of stopped disks). Once a
    # smartctl on each disk is older than --timeout (polled: under load sudo can take longer than a refresh to start one,
    # and then every refresh that looks first starts another) the third refresh finds them and starts none: two at most
    # per disk, which is what 1.72 does and its README says. (A refresh that comes late finds the first already old: one
    # then.)
    log, sudo_log = _stuck_disks_under_sudo(monkeypatch, tmp_path, _signals_reach_nothing, sudo_delay=1)
    tables = []

    def started():
        return [line.split()[0] for line in log.read_text().splitlines()] if log.exists() else []

    def asked_for():
        # sudo calls per disk. Sudo logs each as it starts, before its delay, and a refresh waits --timeout for what it
        # started: so a refresh's own start is in it when that refresh returns, where the smartctl's own log line (after
        # the delay) can still be coming under load. The sign-ins (-v) name no disk.
        calls = [line.split()[-1] for line in sudo_log.read_text().splitlines()] if sudo_log.exists() else []
        return {disk: calls.count(disk) for disk in STUCK_DISKS}
    try:
        for _ in range(2):
            tables.append(statblk.get_drives_info(output="NAME,SMART", timeout=2))
        # up to 30 s, polled: the age is there already when the second refresh returns (4 s in; the first stand-in began 1 s
        # after its sudo call, so it is 3 s old), and 30 s, ten times its 3 s, is for a host where sudo takes long to start
        # one (16 of 16 runs at 1/16 of a CPU passed with it)
        for _ in range(600):
            old = set(STUCK_DISKS) <= statblk.find_stuck_smartctl(2)
            if old:
                break
            time.sleep(0.05)
        assert old, "the stand-ins were not all running and older than --timeout within 30 s: this run proves nothing"
        before = asked_for()
        tables.append(statblk.get_drives_info(output="NAME,SMART", timeout=2))
        assert asked_for() == before, (before, asked_for())  # none for the third: a start of its own would add one
        counts = {disk: started().count(disk) for disk in STUCK_DISKS}
        assert set(counts.values()) <= {1, 2}, counts  # one for each of the first two refreshes at most
        cells = {os.path.basename(disk): "TIMEOUT" for disk in STUCK_DISKS}
        assert [{row[0]: row[1] for row in table[1:]} for table in tables] == [cells] * 3
    finally:
        _kill_what_ran(log, sudo_log)


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="the check for a stuck smartctl reads /proc, which this system has not")
def test_with_no_timeout_a_smartctl_under_sudo_older_than_60_s_gets_no_new_one(monkeypatch, tmp_path):
    # `-t 0 --sudo` with the real scan of /proc: with no --timeout to tell a stuck smartctl by, one older than 60 s counts
    # as stuck (STUCK_AGE_WITH_NO_TIMEOUT). A call reads the three disks with no limit; the stand-ins, sudo's children, stay
    # until released. While they run, a boot clock 61 s ahead makes them older than 60 s for the second call, which finds
    # them: TIMEOUT at once, no new smartctl, no sudo at all (not even `sudo -v`). The first call then reads OK.
    release = tmp_path / "release"
    wait = f'n=0\nwhile [ ! -e {shlex.quote(str(release))} ] && [ $n -lt 1200 ]; do sleep 0.05; n=$((n+1)); done'
    log, sudo_log = _stuck_disks_under_sudo(monkeypatch, tmp_path, _signals_reach_nothing, wait=wait)
    answers = {}
    first = threading.Thread(target=lambda: answers.update(first=statblk.get_drives_info(output="NAME,SMART", timeout=0)))
    try:
        first.start()
        for _ in range(600):  # up to 30 s for the three stand-ins to run
            if log.exists() and len(log.read_text().splitlines()) == len(STUCK_DISKS):
                break
            time.sleep(0.05)
        assert log.exists() and len(log.read_text().splitlines()) == len(STUCK_DISKS), "the stand-ins did not all start"
        sudo_calls = sudo_log.read_text().splitlines()
        real_boot = statblk._boot_seconds
        monkeypatch.setattr(statblk, "_boot_seconds", lambda: real_boot() + 61)
        second = statblk.get_drives_info(output="NAME,SMART", timeout=0)
        assert {row[0]: row[1] for row in second[1:]} == {os.path.basename(disk): "TIMEOUT" for disk in STUCK_DISKS}
        assert sudo_log.read_text().splitlines() == sudo_calls and len(log.read_text().splitlines()) == len(STUCK_DISKS)
    finally:
        release.write_text("")
        first.join(60)
        _kill_what_ran(log, sudo_log)
    assert not first.is_alive()
    assert {row[0]: row[1] for row in answers["first"][1:]} == {os.path.basename(disk): "OK" for disk in STUCK_DISKS}
