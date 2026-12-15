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
    directory the fixture returns), waits for as long as the file `hold` (beside that directory) exists, but for 60 s at
    most (1200 x 0.05 s, as long as the tests' own joins, so that a test that never releases it leaves no stand-in
    running for ever), and then answers PASSED after `sleep 0.3`. The test removes the hold once B's real scan has
    returned, so A's stand-ins are alive through that scan by construction, and the 0.3 s is only what they need to
    answer after it: short against the tests' 30 s, and nothing the scan depends on. The real find_stuck_smartctl stays:
    it is what these tests are about."""
    ready = tmp_path / "ready"
    ready.mkdir()
    smartctl = tmp_path / "smartctl"
    # the wait is bounded (see the docstring) so that a test that fails to release it leaves no stand-in running for ever
    smartctl.write_text("#!/bin/sh\n: > %s/${4##*/}\nn=0\nwhile [ -e %s ] && [ $n -lt 1200 ]; do sleep 0.05; n=$((n+1)); done\n"
                        "sleep 0.3\necho \"SMART overall-health self-assessment test result: PASSED\"\n"
                        % (shlex.quote(str(ready)), shlex.quote(str(tmp_path / "hold"))))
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


# 30 s, not the default 2: with 1/32 of a CPU a stand-in missed a deadline of 2 s (15 of 16 runs read TIMEOUT, in the
# fix round's loops)
@pytest.mark.parametrize("timeout", [None, 30], ids=["no timeout", "a timeout"])
def test_a_call_while_another_reads_its_smartctl_reads_ok(four_disks, monkeypatch, timeout):
    # B starts once one of A's smartctl runs (polled, up to 30 s: a fixed pause could land before they started, and B
    # would meet nothing), and A's stand-ins are held until both of B's scans of /proc have looked at them, so that B
    # always meets them running, however late a scan runs: B's own scan, for one older than --timeout (60 s at -t 0), does
    # not count them (they are children of this process, running, not stuck: the fault 1.71 as built had), and a scan
    # for any smartctl older than 0 s, made first, sees them (recorded).
    ready = four_disks
    hold = ready.parent / "hold"
    hold.write_text("")
    met = []
    real_find_stuck_smartctl = statblk.find_stuck_smartctl

    def find_stuck_smartctl(older_than):
        if threading.current_thread().name == "B":
            # without /proc nothing can be scanned: the stand-in answer (every disk) makes the assertion below true by
            # construction, so it is not made there
            met.append(real_find_stuck_smartctl(0) if os.path.isdir("/proc/self") else set(DISKS))
            result = real_find_stuck_smartctl(older_than)
            hold.unlink()  # after the scan that counts: A's stand-ins were running through it
            return result
        return real_find_stuck_smartctl(older_than)
    monkeypatch.setattr(statblk, "find_stuck_smartctl", find_stuck_smartctl)
    answers = {}

    def call(label):
        answers[label] = _cells(statblk.get_drives_info(output="NAME,SMART", timeout=timeout))
    a = threading.Thread(target=call, args=("A",), name="A")
    b = threading.Thread(target=call, args=("B",), name="B")

    def release():
        try:
            hold.unlink()  # B's wrapper did, after its scans, unless B never got that far
        except FileNotFoundError:
            pass
    try:
        a.start()
        for _ in range(600):
            if any(ready.iterdir()):
                break
            time.sleep(0.05)
        assert any(ready.iterdir()), "none of A's smartctl started within 30 s: this run proves nothing"
        b.start()
        for _ in range(1200):  # up to 60 s: B's scans are done and the hold is removed, or B has ended without reaching it
            if not hold.exists() or not b.is_alive():
                break
            time.sleep(0.05)
        release()  # a B that ended early must not keep A's stand-ins for their 60 s
        a.join(60)
        b.join(60)
    finally:
        release()
    assert answers == {"A": CELLS, "B": CELLS}
    assert len(met) == 1
    if os.path.isdir("/proc/self"):  # without /proc the scan is not made and met is the stand-in answer
        assert set(DISKS) & met[0], "B's scan did not meet A's smartctl running: %s" % met


@pytest.mark.parametrize("timeout", [None, 30], ids=["no timeout", "a timeout"])
def test_a_call_that_shows_no_row_starts_no_smartctl_and_the_next_reads_ok(four_disks, monkeypatch, timeout):
    # -M with nothing mounted reads no row: it starts no smartctl (multiCMD is asked for none: a start that nothing
    # joins may not have left its marker or shown in /proc yet, so what has run by now proves nothing), where 1.71
    # started four and stopped them at its end, and 1.70 left them running. The next call, at once, reads OK.
    ready = four_disks
    asked = []
    real_run_commands = statblk.multiCMD.run_commands
    monkeypatch.setattr(statblk.multiCMD, "run_commands",
                        lambda commands, *a, **k: asked.append(list(commands)) or real_run_commands(commands, *a, **k))
    assert statblk.get_drives_info(output="NAME,SMART", mounted_only=True, timeout=timeout)[1:] == []
    assert asked == []
    assert _cells(statblk.get_drives_info(output="NAME,SMART", timeout=timeout)) == CELLS
    assert len(asked) == 1 and len(asked[0]) == len(DISKS)
    assert sorted(marker.name for marker in ready.iterdir()) == sorted(disk[5:] for disk in DISKS)
