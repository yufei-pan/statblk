import errno
import os
import signal
import stat
import subprocess
import sys
import time

import pytest

import statblk
from fakes import make_proc_process

REAL_BOOT_SECONDS = statblk._boot_seconds


@pytest.fixture(autouse=True)
def boot_1000(monkeypatch):
    monkeypatch.setattr(statblk, "_boot_seconds", lambda: 1000)


def test_old_smartctl_marks_its_disk(tmp_path):
    make_proc_process(tmp_path, 41, ["/usr/sbin/smartctl", "-n", "standby", "-H", "/dev/sda"], age=30)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sda"}


def test_young_smartctl_is_not_stuck(tmp_path):
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=1)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()


def test_other_process_naming_the_disk_is_ignored(tmp_path):
    make_proc_process(tmp_path, 41, ["dd", "if=/dev/zero", "of=/dev/sda"], age=30, comm="dd")
    make_proc_process(tmp_path, 42, ["vi", "/dev/sda"], age=30, comm="vi")
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()


def test_smartctl_under_sudo_is_found_by_the_real_process(tmp_path):
    make_proc_process(tmp_path, 40, ["sudo", "smartctl", "-H", "/dev/sdb"], age=30, comm="sudo")
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sdb"], age=30)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sdb"}


def test_matching_is_by_comm_not_argv0(tmp_path):
    # A script named smartctl run through its shebang has argv[0] "python3" but comm "smartctl".
    make_proc_process(tmp_path, 41, ["python3", "-H", "/dev/sda"], age=30)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sda"}


def test_smartctl_sudo_ran_by_file_descriptor_is_found_by_argv0(tmp_path):
    # sudo with a digest in sudoers runs smartctl by fexecve: before Linux 6.14 its comm is the fd number.
    make_proc_process(tmp_path, 41, ["/usr/sbin/smartctl", "-n", "standby", "-H", "/dev/sda"], age=30, comm="4")
    make_proc_process(tmp_path, 42, ["/usr/bin/python3", "/dev/sdb"], age=30, comm="5")  # another fexecve'd program
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sda"}


def test_comm_with_parentheses_is_not_cut_at_the_first_one(tmp_path):
    # comm "smartctl) (x" must not be read as "smartctl" (cut at the first ')').
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30, comm="smartctl) (x")
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()


def test_no_cmdline_read_for_other_processes(tmp_path, monkeypatch):
    # Reading another process's cmdline touches its memory and can hang on a wedged one.
    make_proc_process(tmp_path, 41, ["dd", "of=/dev/sda"], age=30, comm="dd")
    make_proc_process(tmp_path, 42, ["smartctl", "-H", "/dev/sdb"], age=30)
    make_proc_process(tmp_path, 43, ["smartctl", "-H", "/dev/sdc"], age=1)
    opened = []
    real_read_text = statblk.read_text
    monkeypatch.setattr(statblk, "read_text", lambda path, **kw: opened.append(path) or real_read_text(path, **kw))
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sdb"}
    cmdlines = [p for p in opened if p.endswith("/cmdline")]
    assert cmdlines == [str(tmp_path / "42" / "cmdline")]  # not 41, and not the young 43


def test_age_comes_from_boot_clock_not_proc_uptime(tmp_path):
    # lxcfs: /proc/uptime is the container's (50 s), starttime counts from host boot.
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30, uptime=50)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sda"}


def _list_in_order(monkeypatch, proc, descending):
    """os.listdir(proc) answers its names in ascending or descending order: the kernel's /proc does not sort them, and a
    file system's order is its own, so a test that wants a scan to meet one entry before another sets it."""
    real_listdir = os.listdir

    def listdir(path):
        names = real_listdir(path)
        return sorted(names, reverse=descending) if str(path) == str(proc) else names
    monkeypatch.setattr(statblk.os, "listdir", listdir)


# both orders: a scan that stopped at the first entry it could not use would pass with the one healthy process first
BOTH_ORDERS = pytest.mark.parametrize("descending", [False, True], ids=["41 first", "41 last"])


@BOTH_ORDERS
def test_unreadable_or_vanished_pid_is_skipped(tmp_path, monkeypatch, descending):
    _list_in_order(monkeypatch, tmp_path, descending)
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30)
    (tmp_path / "42").mkdir()  # exited between listdir and read: no files
    make_proc_process(tmp_path, 43, ["smartctl", "-H", "/dev/sdb"], age=30)
    (tmp_path / "43" / "stat").write_text("garbage")
    make_proc_process(tmp_path, 44, ["smartctl", "-H", "/dev/sdc"], age=30)
    (tmp_path / "44" / "stat").write_text("44 (smartctl) D 1 2")  # truncated
    make_proc_process(tmp_path, 45, ["smartctl", "-H", "/dev/sdd"], age=30)
    (tmp_path / "45" / "cmdline").unlink()  # exited after stat
    (tmp_path / "self").mkdir()
    assert _scan(tmp_path, 2) == ({"/dev/sda"}, [])  # a process that is gone is not a scan that could not look


def test_no_proc_is_an_empty_set(tmp_path, monkeypatch):
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30)
    assert _scan(tmp_path / "missing", 2) == (set(), [])  # no /proc: nothing to look at, however often asked
    # no boot clock (macOS, odd platform): nothing to compare against
    def no_clock():
        raise OSError("no CLOCK_BOOTTIME")
    monkeypatch.setattr(statblk, "_boot_seconds", no_clock)
    assert _scan(tmp_path, 2) == (set(), [])


def _scan(proc, older_than):
    """(what find_stuck_smartctl finds in proc, what it says it could not read)."""
    unreadable = []
    found = statblk.find_stuck_smartctl(older_than, proc=str(proc), unreadable=unreadable)
    return found, unreadable


def _fail_reads(monkeypatch, path_end, err):
    """statblk.read_text fails with `err` for a path that ends in path_end, as the kernel would answer."""
    real_read_text = statblk.read_text

    def read_text(path, **kw):
        if path.endswith(path_end):
            raise OSError(err, os.strerror(err), path)
        return real_read_text(path, **kw)
    monkeypatch.setattr(statblk, "read_text", read_text)


# A scan that could not look is not one that found nothing: out of descriptors (EMFILE for this process, ENFILE for the
# host: the few-descriptors case), no memory, an I/O error. find_stuck_disks keeps its record then (c72ddd3 read it as
# "no smartctl runs" and dropped the record, and a second smartctl started beside the stuck one).
COULD_NOT_LOOK = [errno.EMFILE, errno.ENFILE, errno.ENOMEM, errno.EIO]
# Nothing to know, however often asked: gone, denied. hidepid=1 answers EPERM for every other user's process, on every
# scan, so the record would never be dropped there (a healthy disk TIMEOUT for good) if these counted.
NOTHING_TO_SEE = [errno.ENOENT, errno.ESRCH, errno.EACCES, errno.EPERM]


@pytest.mark.parametrize("err", COULD_NOT_LOOK, ids=errno.errorcode.get)
def test_a_listing_that_fails_is_a_scan_that_could_not_look(tmp_path, monkeypatch, err):
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30)
    real_listdir = os.listdir

    def listdir(path):
        if path == str(tmp_path):
            raise OSError(err, os.strerror(err), path)
        return real_listdir(path)
    monkeypatch.setattr(statblk.os, "listdir", listdir)
    found, unreadable = _scan(tmp_path, 0)
    assert found == set() and [e.errno for e in unreadable] == [err]


@BOTH_ORDERS
@pytest.mark.parametrize("where", ["stat", "cmdline"])
@pytest.mark.parametrize("err", COULD_NOT_LOOK, ids=errno.errorcode.get)
def test_a_read_that_fails_is_a_scan_that_could_not_look_and_keeps_what_it_found(tmp_path, monkeypatch, err, where,
                                                                                descending):
    _list_in_order(monkeypatch, tmp_path, descending)
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30)
    make_proc_process(tmp_path, 42, ["smartctl", "-H", "/dev/sdb"], age=30)
    _fail_reads(monkeypatch, "/42/" + where, err)
    found, unreadable = _scan(tmp_path, 2)  # (the age rule uses what a scan found, whatever it could not read)
    assert found == {"/dev/sda"} and [e.errno for e in unreadable] == [err]


@BOTH_ORDERS
@pytest.mark.parametrize("where", ["stat", "cmdline"])
@pytest.mark.parametrize("err", NOTHING_TO_SEE, ids=errno.errorcode.get)
def test_a_process_that_is_gone_or_hidden_is_not_a_scan_that_could_not_look(tmp_path, monkeypatch, err, where, descending):
    _list_in_order(monkeypatch, tmp_path, descending)
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30)
    make_proc_process(tmp_path, 42, ["smartctl", "-H", "/dev/sdb"], age=30)
    _fail_reads(monkeypatch, "/42/" + where, err)
    assert _scan(tmp_path, 0) == ({"/dev/sda"}, [])


@pytest.mark.parametrize("err", NOTHING_TO_SEE, ids=errno.errorcode.get)
def test_a_listing_that_is_denied_or_has_no_proc_is_not_a_scan_that_could_not_look(tmp_path, monkeypatch, err):
    def listdir(path):
        raise OSError(err, os.strerror(err), path)
    monkeypatch.setattr(statblk.os, "listdir", listdir)
    assert _scan(tmp_path, 0) == (set(), [])


def test_a_stat_that_is_not_a_file_is_a_scan_that_could_not_look(tmp_path):
    # a real error from the file system, not one made up: reading a directory (EISDIR)
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30)
    (tmp_path / "41" / "stat").unlink()
    (tmp_path / "41" / "stat").mkdir()
    found, unreadable = _scan(tmp_path, 0)
    assert found == set() and [e.errno for e in unreadable] == [errno.EISDIR]


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="reads the kernel's /proc")
def test_at_the_open_file_limit_the_real_scan_could_not_look_and_find_stuck_disks_keeps_the_record():
    # The few-descriptors case itself, in a process of its own (it lowers the limit): the process holds every descriptor it
    # may, so listing /proc fails (EMFILE). A disk this process stopped a smartctl on stays recorded and counts as stuck;
    # c72ddd3 read the failed scan as "none runs", dropped the record, and started a second smartctl beside the stuck one.
    code = (
        "import errno, os, resource, sys\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "import statblk\n"
        "statblk._STOPPED_SMARTCTL.add('/dev/statblktest-stuck')\n"
        "hard = resource.getrlimit(resource.RLIMIT_NOFILE)[1]\n"
        "resource.setrlimit(resource.RLIMIT_NOFILE, (min(64, hard), hard))\n"
        "held = []\n"
        "while True:\n"
        "    try:\n"
        "        held.append(os.open(sys.argv[2], os.O_RDONLY))\n"
        "    except OSError as e:\n"
        "        assert e.errno == errno.EMFILE, e\n"
        "        break\n"
        "print(sorted(statblk.find_stuck_disks(0)), sorted(statblk._STOPPED_SMARTCTL))\n")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # up to 120 s only for a host busy with other test runs: the child takes well under a second
    done = subprocess.run([sys.executable, "-c", code, root, os.path.join(root, "statblk.py")], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True, timeout=120)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "['/dev/statblktest-stuck'] ['/dev/statblktest-stuck']"


def test_by_id_symlink_argument_resolves_to_the_disk(tmp_path, monkeypatch):
    # /dev/disk/by-id/... is a symlink to the disk; the argument is matched by real path.
    import os
    real_realpath = os.path.realpath
    monkeypatch.setattr(
        os.path, "realpath",
        lambda p: "/dev/sda" if p == "/dev/disk/by-id/ata-FAKE" else real_realpath(p),
    )
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/disk/by-id/ata-FAKE"], age=30)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sda"}


def test_a_young_smartctl_is_found_at_age_zero_under_sudo_or_not(tmp_path):
    # 0 is any age: find_stuck_disks asks for every one when a disk is recorded (stop_smartctl stopped a smartctl on it),
    # with no age to tell it by. Under --sudo the smartctl is sudo's child (or an orphan, once sudo is gone), whoever
    # started it: found all the same.
    make_proc_process(tmp_path, 40, ["sudo", "smartctl", "-H", "/dev/sdb"], age=1, comm="sudo")
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sdb"], age=1)
    make_proc_process(tmp_path, 42, ["smartctl", "-H", "/dev/sdc"], age=1)
    assert statblk.find_stuck_smartctl(0, proc=str(tmp_path)) == {"/dev/sdb", "/dev/sdc"}
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="reads the kernel's /proc")
def test_the_real_proc_shows_a_smartctl_whoever_started_it(tmp_path, monkeypatch):
    # With the kernel's own /proc (its stat layout, a real boot clock): a smartctl that is a child of this process, one
    # that is a shell's child (as sudo's, under --sudo), and one whose parent has gone (what is left once sudo is
    # killed) are all found at age 0. The disks are ones no host has, with this process's id in the name, and the three
    # are the exact set found under those names: the scan looks at every process, so another run's smartctl on /dev/null
    # (the same name on every host) would be found whether or not this run's were.
    monkeypatch.setattr(statblk, "_boot_seconds", REAL_BOOT_SECONDS)
    prefix = "/dev/statblktest%d-" % os.getpid()
    wanted = {prefix + "child", prefix + "grandchild", prefix + "orphan"}
    script = tmp_path / "smartctl"
    script.write_text("#!/bin/sh\nsleep 30\n")
    script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    child = grandchild = orphan = None
    try:
        child = subprocess.Popen([str(script), "-H", prefix + "child"], start_new_session=True)
        # `; true`: the shell starts the smartctl as its own child, and does not replace itself with it
        grandchild = subprocess.Popen(["/bin/sh", "-c", '"$0" -H "$1"; true', str(script), prefix + "grandchild"],
                                      start_new_session=True)
        # the shell leaves at once: the smartctl it started in the background is an orphan
        orphan = subprocess.Popen(["/bin/sh", "-c", '"$0" -H "$1" & exit 0', str(script), prefix + "orphan"],
                                  start_new_session=True)
        orphan.wait()  # its shell is gone before the scan looks, so the smartctl has no parent to find it by
        for _ in range(200):  # up to 200 scans of /proc, 0.05 s apart, for the three to start (10 s, and the scans' own time)
            found = {disk for disk in statblk.find_stuck_smartctl(0) if disk.startswith(prefix)}
            if found == wanted:
                break
            time.sleep(0.05)
        assert found == wanted
    finally:
        for process in (child, grandchild, orphan):  # each leads its own process group, with what it started
            if process is None:
                continue
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except OSError:
                pass
            process.wait()
