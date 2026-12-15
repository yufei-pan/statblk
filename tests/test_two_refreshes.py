"""Two refreshes that meet, with the real multiCMD and a stand-in smartctl that answers PASSED after a moment: one call
while another is reading its smartctl (the library, from two threads), and one right after another that stopped its smartctl
without reading them (-M). A smartctl of another call, or one that is only dying, is not a stuck one: every disk reads OK, as
in 1.70 (1.71 as built counted every smartctl that was a child of the process at -t 0, so the second of two calls at once read
TIMEOUT on every disk, and one right after a stop could read TIMEOUT on a disk whose stopped smartctl was not dead yet)."""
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
    """Four fake disks, each with a stand-in smartctl that answers PASSED after `sleep 0.3`, and ignores INT and TERM (its
    `sleep` too: an ignored signal is inherited), so a stop that does not wait for it leaves it running for the 0.3 s,
    where one that dies at the first signal is gone in a few milliseconds and the test would only sometimes catch it.
    It ignores them only once its shell has run the `trap`, so it also leaves a marker file (the disk's name, in the
    directory the fixture returns) as the next line: a test that must stop it while it ignores them waits for the markers.
    The real find_stuck_smartctl stays: it is what these tests are about."""
    ready = tmp_path / "ready"
    ready.mkdir()
    smartctl = tmp_path / "smartctl"
    smartctl.write_text("#!/bin/sh\ntrap '' INT TERM\n: > %s/${4##*/}\nsleep 0.3\n"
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


def test_a_call_right_after_one_that_stopped_its_smartctl_reads_ok(four_disks, monkeypatch):
    # -M reads no row: the call stops what it started, and waits for it to end: the stand-ins ignore the signals and end
    # after their 0.3 s, so a stop that did not wait would hand the next call four smartctl still running, on disks the
    # record holds (1.71: a stopped smartctl still dying counted as a stuck one, TIMEOUT). The next call, at once, starts
    # its own and reads OK. Two pairs: the first call's record is gone by the second pair.
    # The stop is made to come once every stand-in has left its marker (its `trap` is in force), and while one runs still
    # (asserted): a stop that landed before a stand-in's `trap` killed it at once, and where none ran at the stop, a stop
    # that waited for nothing (STOP_SMARTCTL_WAIT = 0) passed this test. And a scan as the stop returns finds none (asserted
    # too): the second call would find the stand-ins that run still only if it came within their 0.3 s, which under load
    # it may not.
    ready, alive_at_stop, alive_after_stop = four_disks, [], []
    real_stop_smartctl = statblk.stop_smartctl

    def stand_ins_running():
        return set(DISKS) & statblk.find_stuck_smartctl(0)

    def stop_smartctl_when_ready(smart_infos):
        running = any(task is not None and task.thread.is_alive() for task in smart_infos.values())  # not the second call's
        if running:
            for _ in range(600):  # up to 30 s, polled
                if all((ready / disk[5:]).exists() for disk in DISKS):
                    break
                time.sleep(0.05)
            alive_at_stop.append(stand_ins_running())
        real_stop_smartctl(smart_infos)
        if running:
            alive_after_stop.append(stand_ins_running())
    monkeypatch.setattr(statblk, "stop_smartctl", stop_smartctl_when_ready)
    for _ in range(2):
        for marker in ready.iterdir():  # those of the pair before
            marker.unlink()
        assert statblk.get_drives_info(output="NAME,SMART", mounted_only=True, timeout=None)[1:] == []
        assert _cells(statblk.get_drives_info(output="NAME,SMART", timeout=None)) == CELLS
    if os.path.isdir("/proc/self"):  # no /proc: nothing here finds a smartctl
        assert alive_after_stop == [set(), set()]
        # (not all four: where multiCMD starts commands through its exec wrapper, under load they rarely run at once)
        assert len(alive_at_stop) == 2 and all(alive_at_stop), "no stand-in ran at the stop: this run proves nothing"
