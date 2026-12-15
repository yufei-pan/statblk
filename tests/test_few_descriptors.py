"""The real multiCMD with stand-in smartctl commands, run by refresh_few_descriptors.py in a process of its own (it lowers
the open-file limit, which the test run must keep, and the stand-ins are its children): what every smartctl is doing as
a refresh returns and some seconds later, with an open-file limit so low that the smartctl commands of one refresh cannot
all start at once (since multiCMD 1.81 a start waits for a free descriptor): 64 fake disks, a limit of 40."""
import json
import os
import subprocess
import sys

import pytest

import statblk

HERE = os.path.dirname(os.path.abspath(__file__))
# At most 31 smartctl start at once with a limit of 40 (Python 3.11, measured; fewer where multiCMD starts commands
# through its exec wrapper, Python before 3.11), so of 64 disks at least 33 wait. In the first case the stand-ins keep
# printing, so multiCMD's --timeout (the time without output) never kills one, and no descriptor comes free until the
# helper frees them (RELEASE_AFTER past the deadline, to see whether a start that waited begins then): the starts that
# wait wait however late the run is.
DISKS, NOFILE = 64, 40
# SETTLE is how long after the refresh returned a start may still finish starting (one that was under way as it returned:
# its process being created). Measured over 48 runs of each case at 1/8 of a CPU each (Python 3.9, 8 at once on one CPU;
# Python 3.11, 4 at once on half a CPU): the latest start came 0.19 s after the return (b171sb).
SETTLE = 1.5
# How long after the deadline a start may still begin in the deadline case, in seconds: one under way as the deadline's
# stop came (its process being created, or multiCMD's thread waking: multiCMD stamps start_time once the process exists).
# The helper frees the descriptors only RELEASE_AFTER (6.0, refresh_few_descriptors.py) past the deadline, so a start that
# the deadline's stop did not stop begins no sooner than that: with the stop made a no-op, every start that waited began
# that late or later (the case then fails; checked at full speed). With the stop in place none began after the deadline in
# 72 runs at 1/8 of a CPU each (the latest began 1.0 s before it: the starts that can come as the refresh begins), nor in 24
# runs at 1/16. At 1/32 (Python 3.9), with LATE 1.0 (RELEASE_AFTER 1.5, -t 1), this file's first case failed in 3 of 24
# runs in 1.71's first fix round (in one, three starts under way at the deadline began 1.2, 2.4 and 3.3 s after it; in two
# the starved refresh left no start waiting) and in 4 of 24 in the second (starts 1.1 to 2.8 s after it). 4.0 s is past
# the latest of those (3.3 s), and 2.0 s under RELEASE_AFTER. A load nothing here has met (the worst on this host is about
# 1/7).
LATE = 4.0
# where multiCMD's starts cannot wait (a glibc Python without _ctypes, its own limit since 1.81), a start past the limit
# fails at once instead: nothing is left waiting for the refresh to stop
needs_starts_that_wait = pytest.mark.skipif(
    not statblk.multiCMD._STARTS_MAY_WAIT,
    reason="multiCMD's starts do not wait for a free file descriptor on this Python (glibc, no _ctypes)")
# what the helper takes, apart from its root and work
DEFAULTS = dict(disks=DISKS, nofile=NOFILE, hang=False, release=False, delay=0, after=0)


def _refresh(tmp_path, **args):
    """The helper's answer for one refresh: args are the helper's (see its docstring), the rest is set here."""
    args = dict(DEFAULTS, root=os.path.dirname(HERE), work=str(tmp_path), **args)
    # the run takes up to 12 s (the deadline case: its 3 s and RELEASE_AFTER); 120 s is for a host busy with other test runs
    done = subprocess.run([sys.executable, os.path.join(HERE, "refresh_few_descriptors.py"), json.dumps(args)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _never_started(answer):
    """The disks whose smartctl never started, after the refresh returned and some seconds more: each was stopped as
    the refresh returned, ran no stand-in and has no return code, and no smartctl started later than SETTLE after the
    return (1.69 let them start, as descriptors came free, with -t 0)."""
    after = answer["after"]
    never = {disk for disk, task in after.items() if task["start_time"] is None}
    assert never, "the open-file limit left no start waiting at the return: this run proves nothing"
    assert not {disk for disk, task in after.items()
                if task["start_time"] is not None and task["start_time"] > answer["returned"] + SETTLE}, \
        "a start that waited began after the refresh returned"
    assert all(answer["at_return"][disk]["stopped"] and after[disk]["returncode"] is None for disk in never)
    assert not never.intersection(answer["ran_after"])
    return never


@needs_starts_that_wait
def test_a_start_waiting_for_a_descriptor_at_the_deadline_is_stopped_reads_unknown_and_never_runs(tmp_path):
    # Every smartctl hangs. The ones that started by the deadline (-t 3) read TIMEOUT; those that were still waiting
    # for a descriptor are stopped there and read UNKNOWN, and when the hung ones end (the helper kills them once the
    # refresh has returned, freeing their descriptors, RELEASE_AFTER past the deadline) they do not start: the deadline's
    # stop is what keeps them from it, and nothing else stops them. One that started after the deadline is stopped too.
    # (Measured over 48 runs at 1/8 of a CPU each, Python 3.9 and 3.11, with -t 1: 10 or more had started by the
    # deadline, one is needed, and 50 or more never started. -t is also multiCMD's limit for a command that prints
    # nothing: the chatty stand-ins print every 0.1 s, and a starved host that let a gap reach it would stop them and
    # free their descriptors (not seen, only suspected as the cause of 1.71's fix round's "no start waiting"): 3 s is 30
    # times their gap, where 1 s was 10 times.)
    answer = _refresh(tmp_path, timeout=3, mounted_only=False, hang="chatty", release=True, after=1.0)
    never = _never_started(answer)
    after, deadline, cells = answer["after"], answer["deadline"], answer["cells"]
    assert deadline is not None, "the deadline's stop did not come, with smartctl still running at it"
    in_time = {disk for disk, task in after.items() if task["start_time"] is not None and task["start_time"] <= deadline}
    assert in_time
    late = {disk: round(task["start_time"] - deadline, 2) for disk, task in after.items()
            if task["start_time"] is not None and task["start_time"] > deadline + LATE}
    assert not late, "a start began long after the deadline (seconds): its stop did not keep it from starting: %s" % late
    # the deadline's stop stops exactly the ones that had not started by it, and nothing stops the others
    assert {disk: task["stopped"] for disk, task in answer["at_return"].items()} == {
        disk: task["start_time"] is None or task["start_time"] > deadline for disk, task in after.items()}
    assert {disk: cells[disk] for disk in never} == {disk: "UNKNOWN" for disk in never}
    assert {disk: cells[disk] for disk in in_time} == {disk: "TIMEOUT" for disk in in_time}
    assert set(cells.values()) <= {"TIMEOUT", "UNKNOWN"} and len(cells) == DISKS


@needs_starts_that_wait
def test_with_no_timeout_every_row_waits_for_its_smartctl_so_none_is_left_when_the_refresh_returns(tmp_path):
    # -t 0 has no deadline: each row waits for its disk's smartctl, which answers after 1 s; the ones that wait for a
    # descriptor start as others end, wave after wave. Every disk reads OK, and as the refresh returns none runs, none
    # waits to start and none answers later (1.70 and 1.71 stopped what was left at the end of a refresh; 1.72 starts
    # smartctl only for the rows a refresh reads, so nothing is left).
    answer = _refresh(tmp_path, timeout=0, mounted_only=False, delay=1.0, after=SETTLE)
    assert set(answer["cells"].values()) == {"OK"} and len(answer["cells"]) == DISKS
    assert len(answer["ran_after"]) == DISKS
    assert answer["alive_at_return"] == [] and answer["answered_after"] == []
    assert not any(task["stopped"] for task in answer["at_return"].values()) and answer["deadline"] is None


@pytest.mark.parametrize("timeout", [0, 5], ids=["no timeout", "a timeout"])
def test_a_refresh_that_reads_no_row_starts_no_smartctl(tmp_path, timeout):
    # -M with nothing mounted reads no row, so no disk gets a smartctl: none starts, none waits to start for a descriptor,
    # and none starts later (SETTLE). 1.69 let the waiting ones start, wave after wave, as descriptors came free; 1.70
    # stopped those at the refresh's end and left the others running (for ever at -t 0); 1.71 stopped all of them at the
    # end and waited for them.
    answer = _refresh(tmp_path, timeout=timeout, mounted_only=True, delay=1.0, after=SETTLE)
    assert answer["cells"] == {} and answer["at_return"] == {} and answer["ran_after"] == []
