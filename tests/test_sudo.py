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
    # with no terminal multiCMD runs `sudo -v`, then `sudo CMD`; on one, `sudo -v` (or `sudo -n -v`), then `sudo -n CMD`
    sudo = _script(bin_dir / "sudo", f'echo "$*" >> {log}\n[ "$1" = -n ] && shift\n'
                                     f'if [ "$1" = -v ]; then {sign_in}\nexit 0; fi\nexec "$@"\n')
    smartctl_path = _script(bin_dir / "smartctl", f'disk=$4\n{smartctl}\n'
                                                  'echo "SMART overall-health self-assessment test result: PASSED"\n')
    _script(bin_dir / "lsblk", 'echo \'NAME="/dev/sda" SIZE="1000" SERIAL="S-A"\'\n')
    monkeypatch.setenv("PATH", str(bin_dir) + os.pathsep + os.environ.get("PATH", ""))
    monkeypatch.setattr(statblk.multiCMD, "SUDO_PATH", sudo)
    monkeypatch.setattr(statblk.multiCMD, "USE_SUDO", statblk.multiCMD.USE_SUDO)  # put back after the test
    monkeypatch.setattr(statblk.os, "geteuid", lambda: 1000, raising=False)  # as a user: root needs no sudo (3.6's CI job)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", smartctl_path)
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than, unreadable=None: set())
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


def _sudo_run(monkeypatch, capsys, tmp_path, argv, devices=("/dev/sda", "/dev/sda1", "/dev/sdb", "/dev/sdc", "/dev/loop0"),
              sign_in="", smartctl=""):
    """Linux: three disks (sda with a partition) and a loop device; main() with --sudo and argv."""
    log = _stand_ins(monkeypatch, tmp_path, sign_in, smartctl)
    for name in ("sda", "sdb", "sdc"):
        make_sysfs_block(tmp_path, name, size_sectors=8)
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
], ids=["-x SMART", "no disk with SMART"])
def test_no_sudo_when_no_smartctl_runs(monkeypatch, capsys, tmp_path, argv, devices):
    code, rows, asked = _sudo_run(monkeypatch, capsys, tmp_path, argv, devices=devices)
    assert asked == []  # 1.67: sudo -v and sudo lsblk
    assert rows and code == 0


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
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than, unreadable=None: set())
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
    # The test Mac's own diskutil and mount output (tests/macos26.txt) from stand-ins; its whole disks get a smartctl.
    log = _stand_ins(monkeypatch, tmp_path)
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
    code, rows, asked = _main(monkeypatch, capsys, ["-o", "NAME,SMART,MODEL"], log)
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


def test_stop_smartctl_stops_what_runs_or_waits_and_leaves_what_ended(tmp_path):
    # max_threads=2 of 3: two run, the third waits its turn (start_time None). The end of a refresh stops each one still
    # running (multiCMD kills it) or waiting (skipped when its turn comes: return code None); one that ended, and a disk
    # with no smartctl (None), are left alone.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    sleeper = _script(bin_dir / "smartctl", "exec sleep 30\n")
    quick = _script(bin_dir / "quick", "echo ok\n")
    first, second, queued = statblk.multiCMD.run_commands([sleeper] * 3, timeout=0, max_threads=2, quiet=True,
                                                          wait_for_return=False, return_object=True)
    ended, = statblk.multiCMD.run_commands([quick], timeout=0, quiet=True, wait_for_return=False, return_object=True)
    try:
        ended.thread.join(10)
        for _ in range(100):  # up to 10 s for the first two to start
            if first.start_time is not None and second.start_time is not None:
                break
            first.thread.join(0.1)
        assert first.start_time is not None and second.start_time is not None and queued.start_time is None
        assert not ended.thread.is_alive() and ended.returncode == 0
        statblk.stop_smartctl({"/dev/sda": first, "/dev/sdb": second, "/dev/sdc": queued, "/dev/sdd": ended,
                               "/dev/sde": None})
        assert first.stop and second.stop and queued.stop and not ended.stop
        # it waited for them: each one that could be killed is gone by now, and the disks of those are recorded
        assert not first.thread.is_alive() and not second.thread.is_alive() and not queued.thread.is_alive()
        assert statblk._STOPPED_SMARTCTL == {os.path.realpath(disk) for disk in ("/dev/sda", "/dev/sdb", "/dev/sdc")}
    finally:
        for task in (first, second, queued):
            task.stop = True
    for task in (first, second, queued):
        task.thread.join(10)
        assert not task.thread.is_alive()
    assert first.returncode is not None and second.returncode is not None  # killed
    assert queued.start_time is None and queued.returncode is None  # never started


# A smartctl that cannot be stopped, under --sudo: sudo runs it as its own child (fork: the stand-in above ends in
# `exec "$@"`, which makes the smartctl statblk's direct child), so no rule that looks at statblk's own children finds it
# (1.71 as built, at -t 0), and once sudo is killed it is an orphan.
# disks no host has, with this process's id in the name, so that no smartctl of another process (cron, another run of this
# test on the host) is on them: the check for a stuck smartctl looks at every process
STUCK_DISKS = ["/dev/statblktest%d-%s" % (os.getpid(), name) for name in "abc"]
FORKING_SUDO ='[ "$1" = -n ] && shift\n[ "$1" = -v ] && exit 0\necho "sudo $$" >> {log}\n"$@" &\nwait $!\n'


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


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="the check for a stuck smartctl reads /proc, which this system has not")
@pytest.mark.parametrize("timeout", [0, 3])
@pytest.mark.parametrize("signals", [_signals_reach_nothing, _signals_reach_sudo_only],
                         ids=["no signal reaches it", "sudo is killed and leaves it an orphan"])
def test_a_stuck_smartctl_under_sudo_gets_no_new_one_at_any_timeout(monkeypatch, tmp_path, timeout, signals):
    # `-w -M --sudo` on three disks, each refresh reading no row (so each stops its smartctl at the end), and every
    # smartctl stuck: the first refresh stops them and they run on; the next ones find them (one scan for the disks
    # whose smartctl was stopped, of any age and whoever its parent is) and start none, at -t 0 and with a --timeout:
    # one per disk over the run (1.70: one more every refresh at -t 0, and 3 at -t 3 with -w 1). A refresh that shows the
    # rows reads TIMEOUT for them, with no new one either.
    log, sudo_log = tmp_path / "log", tmp_path / "sudo.log"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    sudo = _script(bin_dir / "sudo", FORKING_SUDO.format(log=shlex.quote(str(sudo_log))))
    # a stand-in smartctl stays a shell with a `sleep` child, as a smartctl is a process of its own (comm "smartctl")
    smartctl = _script(bin_dir / "smartctl", f'echo "$4 $$" >> {shlex.quote(str(log))}\nsleep 30\n')
    for name in (os.path.basename(disk) for disk in STUCK_DISKS):
        make_sysfs_block(tmp_path, name, size_sectors=8)
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk.multiCMD, "SUDO_PATH", sudo)
    monkeypatch.setattr(statblk.multiCMD, "USE_SUDO", True)
    monkeypatch.setattr(statblk.multiCMD, "_send", signals)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", smartctl)
    real_find_stuck = statblk.find_stuck_smartctl
    # the age rule is not under test (and a host may run a smartctl that is older than --timeout): only the record is
    monkeypatch.setattr(statblk, "find_stuck_smartctl",
                        lambda older_than, unreadable=None: real_find_stuck(0, unreadable=unreadable) if older_than == 0 else set())
    monkeypatch.setattr(statblk, "IS_DARWIN", False)
    monkeypatch.setattr(statblk, "get_blocks", lambda: list(STUCK_DISKS))
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p)
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: {})
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda p: iter(lambda: (0, 0), None))
    real_stop_smartctl = statblk.stop_smartctl

    def stop_smartctl(smart_infos):
        # -M reads no row, so the stop comes as the smartctl start: wait (up to 10 s) until every stand-in has logged, or
        # sudo, killed before its fork, would leave no smartctl to be stuck
        if any(task is not None for task in smart_infos.values()):
            for _ in range(200):
                if log.exists() and len(log.read_text().splitlines()) == len(STUCK_DISKS):
                    break
                time.sleep(0.05)
        return real_stop_smartctl(smart_infos)
    monkeypatch.setattr(statblk, "stop_smartctl", stop_smartctl)
    started = []
    try:
        for _ in range(3):
            assert statblk.get_drives_info(output="NAME,SMART", mounted_only=True, timeout=timeout)[1:] == []
        rows = statblk.get_drives_info(output="NAME,SMART", timeout=timeout)
        started = [line.split() for line in log.read_text().splitlines()]
        assert sorted(disk for disk, pid in started) == STUCK_DISKS  # one each, over four refreshes
        assert {row[0]: row[1] for row in rows[1:]} == {os.path.basename(disk): "TIMEOUT" for disk in STUCK_DISKS}
        for disk, pid in started:  # the premise: the stop did not end them
            os.kill(int(pid), 0)
    finally:
        for line in sudo_log.read_text().splitlines() if sudo_log.exists() else []:
            try:  # sudo leads its process group (multiCMD starts it so), and the smartctl and its `sleep` are in it
                os.killpg(int(line.split()[1]), signal.SIGKILL)
            except OSError:
                pass
        for disk, pid in started:
            try:
                os.kill(int(pid), signal.SIGKILL)
            except OSError:
                pass
