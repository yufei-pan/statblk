"""Two refreshes that meet, with the real multiCMD and a stand-in smartctl that answers PASSED after a moment: one call
while another is reading its smartctl (the library, from two threads), and one right after another that read no row (-M).
A smartctl of another call is not a stuck one: every disk reads OK, as in 1.70 (1.71 as built counted every smartctl that
was a child of the process at -t 0, so the second of two calls at once read TIMEOUT on every disk)."""
import os
import shlex
import stat
import threading
import time

import pytest

import statblk
from fakes import make_sysfs_block, redirect_sys_class_block

# disks no host has, with this process's id in the name, so that no smartctl of another process (cron, another run of these
# tests on the host) is on them: the checks for a stuck smartctl look at every process
DISKS = ["/dev/statblktest%d-%s" % (os.getpid(), name) for name in "abcd"]
CELLS = {disk[5:]: "OK" for disk in DISKS}


@pytest.fixture
def four_disks(monkeypatch, tmp_path):
    """Four fake disks, each with a stand-in smartctl that leaves a marker file as it starts (the disk's name, in the
    directory the fixture returns) and answers PASSED after `sleep 0.3`. The real find_stuck_smartctl stays: it is what
    these tests are about."""
    ready = tmp_path / "ready"
    ready.mkdir()
    smartctl = tmp_path / "smartctl"
    smartctl.write_text("#!/bin/sh\n: > %s/${4##*/}\nsleep 0.3\n"
                        "echo \"SMART overall-health self-assessment test result: PASSED\"\n" % shlex.quote(str(ready)))
    smartctl.chmod(smartctl.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    for name in (disk[5:] for disk in DISKS):
        make_sysfs_block(tmp_path, name, size_sectors=8)
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", str(smartctl))
    monkeypatch.setattr(statblk, "IS_DARWIN", False)
    monkeypatch.setattr(statblk, "get_blocks", lambda: list(DISKS))
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p)
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: {})
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda p: iter(lambda: (0, 0), None))
    return ready


def _cells(rows):
    return {row[0]: row[1] for row in rows[1:]}


# 30 s, not the default 2: the smartctl answers in 0.3 s, and with 1/32 of a CPU a stand-in missed a deadline of 2 s (15 of
# 16 runs read TIMEOUT, in the fix round's loops)
@pytest.mark.parametrize("timeout", [None, 30], ids=["no timeout", "a timeout"])
def test_a_call_while_another_reads_its_smartctl_reads_ok(four_disks, timeout):
    # B starts once one of A's smartctl runs (up to 30 s for that, polled: a fixed pause could land before they started,
    # and B would meet nothing), and A's run for 0.3 s: they are children of this process, running, and not stuck. One,
    # not all four: where multiCMD starts commands through its exec wrapper (Python before 3.11), under load the four
    # are rarely running at once.
    answers = {}

    def call(label):
        answers[label] = _cells(statblk.get_drives_info(output="NAME,SMART", timeout=timeout))
    a = threading.Thread(target=call, args=("A",))
    b = threading.Thread(target=call, args=("B",))
    a.start()
    if os.path.isdir("/proc/self"):
        for _ in range(600):
            started = bool(set(DISKS) & statblk.find_stuck_smartctl(0))
            if started:
                break
            time.sleep(0.05)
    else:  # no /proc: nothing here finds a smartctl, so a pause only overlaps the two
        time.sleep(0.1)
        started = True
    b.start()
    a.join(60)
    b.join(60)
    assert answers == {"A": CELLS, "B": CELLS}
    assert started, "none of A's smartctl was seen running within 30 s: this run proves nothing"


@pytest.mark.parametrize("timeout", [None, 30], ids=["no timeout", "a timeout"])
def test_a_call_that_shows_no_row_starts_no_smartctl_and_the_next_reads_ok(four_disks, timeout):
    # -M with nothing mounted reads no row: it starts no smartctl (no stand-in leaves its marker, none runs), where 1.71
    # started four and stopped them at its end, and 1.70 left them running. The next call, at once, reads OK.
    ready = four_disks
    assert statblk.get_drives_info(output="NAME,SMART", mounted_only=True, timeout=timeout)[1:] == []
    assert list(ready.iterdir()) == []
    if os.path.isdir("/proc/self"):  # no /proc: nothing here finds a smartctl
        assert not set(DISKS) & statblk.find_stuck_smartctl(0)
    assert _cells(statblk.get_drives_info(output="NAME,SMART", timeout=timeout)) == CELLS
    assert sorted(marker.name for marker in ready.iterdir()) == sorted(disk[5:] for disk in DISKS)
