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
    monkeypatch.setattr(statblk, "read_text", lambda path: opened.append(path) or real_read_text(path))
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sdb"}
    cmdlines = [p for p in opened if p.endswith("/cmdline")]
    assert cmdlines == [str(tmp_path / "42" / "cmdline")]  # not 41, and not the young 43


def test_age_comes_from_boot_clock_not_proc_uptime(tmp_path):
    # lxcfs: /proc/uptime is the container's (50 s), starttime counts from host boot.
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=30, uptime=50)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sda"}


def test_unreadable_or_vanished_pid_is_skipped(tmp_path):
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
    # no boot clock (macOS, odd platform): nothing to compare against
    def no_clock():
        raise OSError("no CLOCK_BOOTTIME")
    monkeypatch.setattr(statblk, "_boot_seconds", no_clock)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == set()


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


def test_with_a_parent_only_its_own_children_count_of_any_age(tmp_path):
    # -t 0: no age to tell a stuck smartctl by (0 is any age), and one of another tool that runs for a moment beside ours is
    # not stuck: statblk asks for the smartctl it started itself (its children), which an earlier refresh could not stop.
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=1, ppid=7)  # ours
    make_proc_process(tmp_path, 42, ["smartctl", "-H", "/dev/sdb"], age=30, ppid=1)  # another tool's, an old one
    make_proc_process(tmp_path, 43, ["smartctl", "-H", "/dev/sdc"], age=1, ppid=8)  # another statblk's, a young one
    assert statblk.find_stuck_smartctl(0, proc=str(tmp_path), parent=7) == {"/dev/sda"}
    assert statblk.find_stuck_smartctl(0, proc=str(tmp_path)) == {"/dev/sda", "/dev/sdb", "/dev/sdc"}


def test_with_a_parent_the_age_still_applies(tmp_path):
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sda"], age=1, ppid=7)
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path), parent=7) == set()
    assert statblk.find_stuck_smartctl(0, proc=str(tmp_path), parent=7) == {"/dev/sda"}


def test_a_smartctl_under_sudo_is_not_found_by_the_parent_but_by_its_age(tmp_path):
    # under --sudo the smartctl can be sudo's child, so with a parent the check does not see it (as 1.70 at -t 0)
    make_proc_process(tmp_path, 40, ["sudo", "smartctl", "-H", "/dev/sdb"], age=30, comm="sudo", ppid=7)
    make_proc_process(tmp_path, 41, ["smartctl", "-H", "/dev/sdb"], age=30, ppid=40)
    assert statblk.find_stuck_smartctl(0, proc=str(tmp_path), parent=7) == set()
    assert statblk.find_stuck_smartctl(2, proc=str(tmp_path)) == {"/dev/sdb"}


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="reads the kernel's /proc")
def test_the_real_proc_gives_the_parent_in_the_field_the_check_reads(tmp_path, monkeypatch):
    # The fakes above write the parent's pid where the kernel's /proc does (field 4); here a real child of this process
    # is found by it, and its own child (a grandchild of ours) is not.
    monkeypatch.setattr(statblk, "_boot_seconds", REAL_BOOT_SECONDS)
    script = tmp_path / "smartctl"
    script.write_text("#!/bin/sh\nsleep 30\n")
    script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    child = subprocess.Popen([str(script), "-H", "/dev/null"], start_new_session=True)
    # `; true`: the shell starts the smartctl as its own child, and does not replace itself with it
    grandchild = subprocess.Popen(["/bin/sh", "-c", '"$0" -H /dev/zero; true', str(script)], start_new_session=True)
    try:
        for _ in range(200):  # up to 10 s for the grandchild to start
            if "/dev/zero" in statblk.find_stuck_smartctl(0):
                break
            time.sleep(0.05)
        assert {"/dev/null", "/dev/zero"} <= statblk.find_stuck_smartctl(0)
        assert statblk.find_stuck_smartctl(0, parent=os.getpid()) == {"/dev/null"}
        assert statblk.find_stuck_smartctl(0, parent=grandchild.pid) == {"/dev/zero"}
    finally:
        for process in (child, grandchild):  # each leads its own process group, with what it started
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
