"""The real multiCMD with stand-in smartctl commands, run by refresh_few_descriptors.py in a process of its own (it lowers
the open-file limit, which the test run must keep, and the stand-ins are its children): what every smartctl is doing as
a refresh returns and some seconds later. The first two cases use an open-file limit so low that the smartctl commands
of one refresh cannot all start at once (since multiCMD 1.81 a start waits for a free descriptor): 64 fake disks, a
limit of 40. The others do not need the limit."""
import json
import os
import subprocess
import sys

import pytest

import statblk

HERE = os.path.dirname(os.path.abspath(__file__))
# At most 31 smartctl start at once with a limit of 40 (Python 3.11, measured; fewer where multiCMD starts commands
# through its exec wrapper, Python before 3.11), so of 64 disks at least 33 wait. In the first case the stand-ins keep
# printing, so multiCMD's --timeout (the time without output) never kills one before the refresh does, and no descriptor
# comes free until the helper frees them (RELEASE_AFTER past the deadline, to see whether a start that waited begins
# then): the starts that wait wait however late the run is.
DISKS, NOFILE = 64, 40
# The second case's stand-ins answer after DELAY seconds, which is when the descriptors of a wave come free and the
# next starts, where a refresh leaves them to. SETTLE is how long after the refresh returned a start may still finish
# starting (one that was under way as it returned: its process being created), and it is shorter than DELAY, so that a
# start that waited, or an answer, still shows (1.69 and 1.70). Measured over 48 runs of each case at 1/8 of a CPU each
# (Python 3.9, 8 at once on one CPU; Python 3.11, 4 at once on half a CPU): the latest start came 0.19 s after the return
# (b171sb, before the end of a refresh waited for what it stopped; 1.71's fix round: none came after it, 72 runs of each case).
DELAY, SETTLE = 3.0, 1.5
# How long a test waits for what must come (every stand-in gone, every one started) before it fails, in seconds. The end of
# a refresh waits for the stand-ins it stops, and stopping 16 or 64 took 0.4 s at most at 1/8 of a CPU each (Python
# 3.9 and 3.11, 24 and 16 runs of each case, fix round f171sb), so 20 s is 50 times that. A wait ends as soon as what it waits
# for holds.
WAIT_BOUND = 20
# How long after the deadline a start may still begin in the deadline case, in seconds: one under way as the deadline's
# stop came (its process being created, or multiCMD's thread waking: multiCMD stamps start_time once the process exists).
# The helper frees the descriptors only RELEASE_AFTER (6.0, refresh_few_descriptors.py) past the deadline, so a start that
# the deadline's stop did not stop begins no sooner than that: with the stop made a no-op, every start that waited began
# that late or later (the case then fails; checked at full speed). With the stop in place none began after the deadline in
# 72 runs at 1/8 of a CPU each (the latest began 1.0 s before it: the starts that can come as the refresh begins), nor in 24
# runs at 1/16. At 1/32 (Python 3.9), with LATE 1.0 (RELEASE_AFTER 1.5, -t 1), this file's first case failed in 3 of 24
# runs in the first fix round (in one, three starts under way at the deadline began 1.2, 2.4 and 3.3 s after it; in two the
# starved refresh left no start waiting) and in 4 of 24 in the second (starts 1.1 to 2.8 s after it). 4.0 s is past the
# latest of those (3.3 s), and 2.0 s under RELEASE_AFTER. A load nothing here has met (the worst on this host is about 1/7).
LATE = 4.0
# where multiCMD's starts cannot wait (a glibc Python without _ctypes, its own limit since 1.81), a start past the limit
# fails at once instead: nothing is left waiting for the refresh to stop
needs_starts_that_wait = pytest.mark.skipif(
    not statblk.multiCMD._STARTS_MAY_WAIT,
    reason="multiCMD's starts do not wait for a free file descriptor on this Python (glibc, no _ctypes)")
# what the helper takes, apart from its root and work
DEFAULTS = dict(disks=DISKS, nofile=NOFILE, hang=False, release=False, delay=0, settle=0, until=None, after=0,
                unkillable=False, second=False)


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
    # rows are read, freeing their descriptors, RELEASE_AFTER past the deadline) they do not start: the deadline's stop is
    # what keeps them from it, and the end of the refresh comes too late for that. One that started after the deadline is
    # stopped too. (Measured over 48 runs at 1/8 of a CPU each, Python 3.9 and 3.11, with -t 1: 10 or more had started by
    # the deadline, one is needed, and 50 or more never started. -t is also multiCMD's limit for a command that prints
    # nothing: the chatty stand-ins print every 0.1 s, and a starved host that let a gap reach it would stop them and
    # free their descriptors (not seen, only suspected as the cause of the fix round's "no start waiting"): 3 s is 30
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
    # (the refresh's end stops every one still running, so what the in-time ones' flags read at the return is not set)
    assert all(task["stopped"] for disk, task in answer["at_return"].items() if disk not in in_time)
    assert {disk: cells[disk] for disk in never} == {disk: "UNKNOWN" for disk in never}
    assert {disk: cells[disk] for disk in in_time} == {disk: "TIMEOUT" for disk in in_time}
    assert set(cells.values()) <= {"TIMEOUT", "UNKNOWN"} and len(cells) == DISKS


@needs_starts_that_wait
def test_with_no_timeout_a_start_still_waiting_when_the_refresh_returns_is_stopped_and_never_runs(tmp_path):
    # -t 0 has no deadline, and -M reads no row, so no smartctl is joined: the refresh returns with the starts that
    # wait still waiting. Each smartctl answers after DELAY, which frees descriptors: 1.69 let the waiting ones start,
    # wave after wave, beside the next refresh's own on the same disk in watch mode. 1.70 stopped those, and let the
    # ones that had started answer; 1.71 stops them too: none answers after the refresh returned (one that answered
    # before it, a refresh that took longer than DELAY, was not stopped too late), and none runs on.
    answer = _refresh(tmp_path, timeout=0, mounted_only=True, delay=DELAY, until="gone", settle=WAIT_BOUND,
                      after=DELAY + 1 - SETTLE)
    _never_started(answer)
    assert answer["ran_after"], "no smartctl started: this run proves nothing (the answers below hold with none)"
    assert answer["cells"] == {} and answer["deadline"] is None
    assert answer["alive_settled"] == [] and answer["answered_after"] == []


@pytest.mark.parametrize("timeout", [0, 5], ids=["no timeout", "a timeout"])
def test_a_smartctl_still_running_when_the_refresh_returns_is_stopped(tmp_path, timeout):
    # -M leaves every row unread, and every smartctl hangs: the ones that started were not stopped when the refresh
    # returned, so a watch refresh made after a pause shorter than --timeout (or at -t 0, whatever the pause) started
    # another beside each, one more a refresh (1.70, 1.69 the same). No open-file limit here: all of them start. 1.70
    # leaves them running for the 5 s of --timeout, and for ever at -t 0; the stop now ends them, so none runs as the
    # refresh returns (alive_at_return). This stand-in dies at the stop's first signal, so the test shows the stop, not
    # its wait (tests/test_two_refreshes.py's stop test shows the wait). The helper's look after it ends when they are gone: not a proof of its own
    # at -t 5, where multiCMD's own 5 s timeout kills them inside that look even when nothing stopped them.
    answer = _refresh(tmp_path, timeout=timeout, mounted_only=True, hang="silent", disks=16, nofile=None, until="gone",
                      settle=WAIT_BOUND)
    assert answer["ran_after"], "no smartctl started (at any time): this run proves nothing"
    assert answer["alive_at_return"] == []
    assert answer["alive_settled"] == []


# 30 s, not 3: multiCMD itself gives up on a stand-in that prints nothing --timeout after it started, and 2 s more for
# its kill path (no signal reaches here), and its task then ends with the process still running: the end of the refresh
# neither stops nor records that one (statblk's own age rule finds it; the helper has none). A refresh starved past that
# point failed here at `earlier <= skipped_second`, a disk with a stand-in still running that the second refresh did not
# skip (1 of 24 runs at 1/32 of a CPU, with 3 s; the same failure with a 7 s pause put in before the end stop, at full
# speed).
@pytest.mark.parametrize("timeout", [0, 30], ids=["no timeout", "a timeout"])
def test_no_smartctl_starts_on_a_disk_whose_earlier_one_cannot_be_stopped(tmp_path, timeout):
    # The stand-ins hang and multiCMD's signals reach nothing, as for a smartctl in uninterruptible I/O on a dying
    # disk: the refresh stops them, and they run on. The check for a stuck smartctl counts only one older than --timeout
    # (-t 0: no check at all), so 1.70 started another beside each at -t 0, one more a refresh, and with `-w 1 -t 3`
    # three at once. 1.71 gives a disk where a smartctl that the end of a refresh stopped still runs none, whatever
    # its age and its parent (the second refresh comes once every start of the first has begun).
    if not os.path.isdir("/proc/self"):
        pytest.skip("the check reads /proc, which this system has not")
    answer = _refresh(tmp_path, timeout=timeout, mounted_only=True, hang="silent", disks=16, nofile=None,
                      unkillable=True, second=True, until="started", settle=WAIT_BOUND)
    earlier = set(answer["alive_before_second"])
    assert earlier, "no stand-in was running before the second refresh: this run proves nothing"
    assert earlier <= set(answer["skipped_second"])
    assert max(answer["alive_end"].values()) == 1
    # none ended, so the end of the first refresh spent the whole wait for them, once for all 16 (not 16 times: below
    # WAIT_BOUND). The 0.1 s is for the helper's clock (time.time) against the wait's (monotonic).
    assert statblk.STOP_SMARTCTL_WAIT - 0.1 <= answer["stop_took"] < WAIT_BOUND
