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


@pytest.mark.parametrize("comm", ["smartctl.distri", "4"], ids=["comm", "by-descriptor"])
def test_a_smartctl_that_a_wrapper_runs_under_another_name_is_found(tmp_path, comm):
    # Debian's diversion: /usr/sbin/smartctl is a wrapper that execs smartctl.distrib, whose comm the kernel cuts at 15
    # bytes. Up to 1.72 the stuck one was not seen, and every refresh left one more beside it.
    make_proc_process(tmp_path, 41, ["/usr/sbin/smartctl.distrib", "-n", "standby", "-H", "/dev/sda"], age=30, comm=comm)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sda"}


def test_a_name_that_only_begins_like_smartctl_is_another_program(tmp_path):
    make_proc_process(tmp_path, 41, ["smartctld", "/dev/sda"], age=30, comm="smartctld")
    make_proc_process(tmp_path, 42, ["/usr/bin/smartctl_exporter", "/dev/sdb"], age=30, comm="smartctl_export")
    make_proc_process(tmp_path, 43, ["/usr/sbin/smartctl-all", "/dev/sdc"], age=30, comm="4")
    # a script of the operator's own, run by its #! line: comm is its name, argv[0] its interpreter
    make_proc_process(tmp_path, 44, ["/bin/sh", "/usr/local/bin/smartctl.sh", "/dev/sdd"], age=30, comm="smartctl.sh")
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()


def test_a_real_smartctl_behind_a_wrapper_is_found(tmp_path, monkeypatch):
    # The kernel's own /proc: a shell wrapper named smartctl that execs a program named smartctl.distrib (Python here).
    if not os.path.isdir("/proc/self"):
        pytest.skip("no /proc")
    (tmp_path / "smartctl.distrib").symlink_to(sys.executable)
    wrapper = tmp_path / "smartctl"
    wrapper.write_text('#!/bin/sh\nexec "%s" "$@"\n' % (tmp_path / "smartctl.distrib"))
    wrapper.chmod(0o755)
    monkeypatch.setattr(statblk, "_boot_seconds", REAL_BOOT_SECONDS)
    disk = "/dev/statblk-test-no-such-disk"
    proc = subprocess.Popen([str(wrapper), "-c", "import time; time.sleep(60)", disk])
    try:
        deadline = time.monotonic() + 10  # it counts once older than 0.5 s: a generous wait for a loaded host
        while disk not in statblk.find_stuck_smartctl(0.5) and time.monotonic() < deadline:
            time.sleep(0.1)
        assert disk in statblk.find_stuck_smartctl(0.5)
    finally:
        proc.kill()
        proc.wait()


def test_comm_with_parentheses_is_not_cut_at_the_first_one(tmp_path):
    # comm "smartctl) (x" must not be read as "smartctl" (cut at the first ')').
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30, comm="smartctl) (x")
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()


def test_no_cmdline_read_for_other_processes(tmp_path, monkeypatch):
    # Reading another process's cmdline touches its memory and can hang on a wedged one.
    make_proc_process(tmp_path, 41, ["dd", "of=/dev/sda"], age=30, comm="dd")
    make_proc_process(tmp_path, 42, ["smartctl", "-H", "/dev/sdb"], age=30)
    make_proc_process(tmp_path, 43, ["smartctl", "-H", "/dev/sdc"], age=1)
    make_proc_process(tmp_path, 44, ["smartctl", "-H", "/dev/sdd"], age=30, uids=(os.getuid() + 1, os.getuid() + 1))
    opened = []
    real_read_text = statblk.read_text
    monkeypatch.setattr(statblk, "read_text", lambda path: opened.append(path) or real_read_text(path))
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sdb"}
    cmdlines = [p for p in opened if p.endswith("/cmdline")]
    assert cmdlines == [str(tmp_path / "42" / "cmdline")]  # not 41, not the young 43, and not another user's 44


def test_age_comes_from_boot_clock_not_proc_uptime(tmp_path):
    # lxcfs: /proc/uptime is the container's (50 s), starttime counts from host boot.
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30, uptime=50)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sda"}


@pytest.mark.parametrize("uids, found", [((0, 0), True), ((1234, 1234), True), ((1234, 0), True), ((4321, 4321), False),
                                         ((4321, 0), False), ((0, 4321), False), (None, False)],
                         ids=["root", "this user", "this user, setuid", "another", "another real user", "another effective user",
                              "no status"])
def test_a_smartctl_counts_where_root_or_this_user_runs_it(tmp_path, monkeypatch, uids, found):
    monkeypatch.setattr(statblk.os, "getuid", lambda: 1234)
    d = make_proc_process(tmp_path, 41, ["/usr/sbin/smartctl", "-H", "/dev/sda"], age=30, uids=uids or (0, 0))
    if uids is None:
        (d / "status").unlink()  # gone since its stat was read
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == ({"/dev/sda"} if found else set())


def _list_in_order(monkeypatch, proc, descending):
    """os.listdir(proc) answers its names in ascending or descending order: the fake /proc here is a directory, whose order
    is the file system's own, so a test that wants a scan to meet one entry before another sets it."""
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
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sda"}


def test_no_proc_is_an_empty_set(tmp_path, monkeypatch):
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path / "missing")) == set()
    # a /proc but no boot clock (a platform that has one and not CLOCK_BOOTTIME; macOS has no /proc, and the scan returns
    # at that, above, before it reaches the clock): nothing to compare against
    def no_clock():
        raise OSError("no CLOCK_BOOTTIME")
    monkeypatch.setattr(statblk, "_boot_seconds", no_clock)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()


@pytest.mark.parametrize("error, said", [(OSError(errno.EMFILE, "Too many open files"), True),
                                         (FileNotFoundError(errno.ENOENT, "No such file or directory"), False)],
                         ids=["out of descriptors", "no /proc"])
def test_a_listing_that_fails_finds_none_and_says_so_under_debug_unless_there_is_no_proc(tmp_path, monkeypatch, capsys,
                                                                                       error, said):
    # A scan that could not look finds none: the disk then gets its smartctl, whose own answer is the cell (a stuck one
    # reads TIMEOUT after --timeout), never a cell made up from the scan. --debug says it could not look; a host with no
    # /proc (macOS) has nothing to look at, every refresh, and is not reported.
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30)
    real_listdir = os.listdir

    def listdir(path):
        if str(path) == str(tmp_path):
            raise error
        return real_listdir(path)
    monkeypatch.setattr(statblk.os, "listdir", listdir)
    monkeypatch.setattr(statblk, "_DEBUG_MODE", True)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()
    assert ("DEBUG [find_stuck_smartctl]" in capsys.readouterr().err) is said


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="reads the kernel's /proc")
def test_at_the_open_file_limit_the_real_scan_finds_none_and_says_so_under_debug():
    # The few-descriptors case itself, in a process of its own (it lowers the limit): the process holds every descriptor
    # it may, so listing /proc fails (EMFILE). The scan finds nothing and raises nothing, and --debug says why.
    code = (
        "import errno, os, resource, sys\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "import statblk\n"
        "statblk._DEBUG_MODE = True\n"
        "hard = resource.getrlimit(resource.RLIMIT_NOFILE)[1]\n"
        "resource.setrlimit(resource.RLIMIT_NOFILE, (min(64, hard), hard))\n"
        "held = []\n"
        "while True:\n"
        "    try:\n"
        "        held.append(os.open(sys.argv[2], os.O_RDONLY))\n"
        "    except OSError as e:\n"
        "        assert e.errno == errno.EMFILE, e\n"
        "        break\n"
        "print(sorted(statblk.find_stuck_smartctl(0)))\n")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # up to 120 s only for a host busy with other test runs: the child takes well under a second
    done = subprocess.run([sys.executable, "-c", code, root, os.path.join(root, "statblk.py")], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True, timeout=120)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "[]"
    assert "DEBUG [find_stuck_smartctl]: [Errno %d]" % errno.EMFILE in done.stderr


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


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="reads the kernel's /proc")
def test_the_real_proc_shows_a_smartctl_whoever_started_it(tmp_path, monkeypatch):
    # With the kernel's own /proc (its stat layout, a real boot clock): a smartctl that is a child of this process, one
    # that is a shell's child (as sudo's, under --sudo), and one whose parent has gone (what is left once sudo is
    # killed) are all found by a scan for one older than 0 s. The disks are ones no host has, with this process's id in
    # the name, and the three are the exact set found under those names: the scan looks at every process, so another
    # run's smartctl on /dev/null (the same name on every host) would be found whether or not this run's were.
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
