"""Not a test: run by test_few_descriptors.py, in a process of its own because it lowers the open-file limit and runs
stand-in smartctl commands. One (or two) real get_drives_info() refresh of many fake disks, each with a stand-in smartctl,
through the real multiCMD that statblk imports (an installed one of 1.83 or later, else the embedded copy): with the limit
low only some of the smartctl commands can start at once, and the rest
wait for a free descriptor.

argv[1], a JSON object: root (statblk's directory), work (an empty directory for the stand-ins), disks, nofile (the
open-file limit; null: left as it is), timeout (statblk's -t), mounted_only (-M: no row is read, so no smartctl is
joined), hang (the stand-ins never answer: "silent" ones run `sleep 30`, which multiCMD's --timeout, the time without
output, stops; "chatty" ones print a line every 0.1 s, which it never stops; else they answer PASSED after `delay`
seconds), release (as the refresh ends, once its deadline is RELEASE_AFTER seconds past, or at once where it has none
(-t 0), kill every stand-in that runs, which frees the descriptors, and give the starts that wait 0.3 s), delay, settle
(up to this many seconds after the refresh returned, to watch which stand-ins still run) and until (what ends that watch
early: "gone", no stand-in runs;
"started", a stand-in has started on every disk; null: the watch lasts the whole of settle), after (seconds more to wait),
unkillable (multiCMD's signals reach nothing, as for a smartctl in uninterruptible I/O: what it stops runs on), second
(a second refresh follows the first, after the watch; its start_smartctl is asked which disks it gave no smartctl).
The refresh's end stops what runs, and first waits (up to FIRST_START_BOUND seconds) until one stand-in has started: a
refresh that returned before any did would prove nothing.
Prints one JSON object: the refresh's rows (cells), the deadline it used (a time.time() value; None at -t 0), when it
returned, each disk's smartctl (start_time, whether it was stopped, return code) as it returned (at_return) and `after`
seconds later (after), the disks whose stand-in ran (each logs its disk and pid when it starts), the disks whose
stand-in answered after the refresh returned (answered_after: the helper marks the return in the answers' file, so
an answer made before it, by a refresh that took longer than the stand-ins' delay, is not one), the disks with a stand-in
running as it returned (alive_at_return), how long the first refresh's end stop took (stop_took, seconds) and the disks
with one running when the watch ended (alive_settled). With `second`: the disks with one running before the second
refresh (alive_before_second), the disks it gave no smartctl (skipped_second), and how many stand-ins run per disk at the
end (alive_end). Every stand-in is killed, with what it started, before the helper ends."""
import json
import os
import resource
import shlex
import signal
import stat
import sys
import time
from pathlib import Path

args = json.loads(sys.argv[1])
if args["nofile"]:
    hard = resource.getrlimit(resource.RLIMIT_NOFILE)[1]
    resource.setrlimit(resource.RLIMIT_NOFILE, (min(args["nofile"], hard), hard))
sys.path.insert(0, args["root"])
import statblk  # noqa: E402
from fakes import make_sysfs_block, redirect_sys_class_block  # noqa: E402  (tests/ is where this script is)


class Patch:
    """What redirect_sys_class_block needs of pytest's monkeypatch."""
    def setattr(self, obj, name, value):
        setattr(obj, name, value)


work = Path(args["work"])
(work / "bin").mkdir()
log, answered = work / "log", work / "answered"
log.write_text("")
answered.write_text("")
# read (and, for the answers, marked) through handles opened now: with the open-file limit this low the starts can take
# every descriptor, and opening a file to look at what they did would fail
log_in, answered_in, answered_out = open(str(log)), open(str(answered)), open(str(answered), "a")
# how long the end of a refresh waits for a first stand-in to start, before it stops them, in seconds (the wait ends as soon
# as one has). It lasted 0.4 s at most in 48 runs at 1/8 of a CPU each (Python 3.9: 0.40 s, 3.11: 0.09 s; most 0, as one had
# started by then), so 20 s is 50 times that. A run that sees none by then goes on, and the test that reads its answer
# asserts that a stand-in ran (ran_after), as a run with none proves nothing
FIRST_START_BOUND = 20
# how long past its deadline the release of case A waits to free the descriptors, in seconds: a start that the deadline's
# stop did not stop begins only then, and the test (LATE, 4.0 s, in test_few_descriptors.py) tells that from one under way
# at the deadline, which began 3.3 s after it at the latest, at 1/32 of a CPU (the reasons are there). 6.0 s is 2.0 s past LATE
RELEASE_AFTER = 6.0
smartctl = work / "bin" / "smartctl"
# $4 is the disk (`smartctl -n standby -H DISK`); a hung one stays a shell with a `sleep` child, as a smartctl is a
# process of its own (comm "smartctl"), which find_stuck_smartctl looks for
smartctl.write_text("#!/bin/sh\necho \"$4 $$\" >> %s\n" % shlex.quote(str(log)) + (
    "sleep 30\n" if args["hang"] == "silent" else
    "while :; do echo tick; sleep 0.1; done\n" if args["hang"] == "chatty" else
    "sleep %s\necho \"$4\" >> %s\necho 'SMART overall-health self-assessment test result: PASSED'\n" % (
        args["delay"], shlex.quote(str(answered)))))
smartctl.chmod(smartctl.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
# names no host has, with this process's id in them, so that no smartctl of another process (another run of these tests on the
# host too) is on these disks: the check for a stuck smartctl looks at every process
names = ["statblktest%d-%03d" % (os.getpid(), i) for i in range(args["disks"])]
for name in names:
    make_sysfs_block(work, name, size_sectors=8)
redirect_sys_class_block(work, Patch())
statblk.IS_DARWIN = False
statblk.SMARTCTL_PATH = str(smartctl)
real_find_stuck_smartctl = statblk.find_stuck_smartctl
# the check for a smartctl older than --timeout looks at every smartctl of the host, whatever its disk: not for a test.
# The one for a disk where an earlier refresh stopped a smartctl (age 0) is: it is what this helper tests
statblk.find_stuck_smartctl = lambda older_than, unreadable=None: (
    real_find_stuck_smartctl(0, unreadable=unreadable) if older_than == 0 else set())
if args["unkillable"]:
    statblk.multiCMD._send = lambda proc, pgid, sig: None
statblk.get_blocks = lambda: ["/dev/" + name for name in names]
statblk.is_block_device = lambda p: True
statblk.get_partition_parent_name = lambda p: p
statblk.parseMount = lambda timeout=0, unanswered=None: {}
statblk.get_read_write_rate_throughput_iter = lambda p: iter(lambda: (0, 0), None)

tasks = {}
calls = []
deadlines = []
stop_took = []
real_start_smartctl, real_stop_late_smartctl = statblk.start_smartctl, statblk.stop_late_smartctl
real_stop_smartctl = statblk.stop_smartctl


def start_smartctl(*a, **k):
    result = real_start_smartctl(*a, **k)
    calls.append(result)
    tasks.update({disk: task for disk, task in result.items() if task is not None})
    return result


def stop_late_smartctl(smart_infos, deadline_wall):
    deadlines.append(deadline_wall)
    return real_stop_late_smartctl(smart_infos, deadline_wall)


def wait_until(condition, bound):
    """Wait for condition() up to `bound` seconds; whether it held."""
    end = time.time() + bound
    while not condition():
        if time.time() >= end:
            return False
        time.sleep(0.01)
    return True


def stop_smartctl(smart_infos):
    # the refresh ends as the stand-ins start, and one that returned before any had would prove nothing
    wait_until(started, FIRST_START_BOUND)
    if args["release"]:
        # The rows are read: what runs is killed, as if it ended at last, and its descriptors come free, once the
        # deadline is well past (a start that comes after it, as these do, is one the deadline's stop did not stop). A
        # start that still waits then begins in the 0.3 s given, unless the refresh stopped it at its deadline (the
        # refresh's own stop of everything left comes next). With no deadline (-t 0) there is nothing to wait for: at once.
        if deadlines:
            time.sleep(max(0.0, deadlines[-1] + RELEASE_AFTER - time.time()))
        for disk, pid in started():
            try:
                os.killpg(pid, signal.SIGKILL)
            except OSError:
                pass
        time.sleep(0.3)
    began = time.time()
    try:
        return real_stop_smartctl(smart_infos)
    finally:
        stop_took.append(time.time() - began)


statblk.start_smartctl, statblk.stop_late_smartctl = start_smartctl, stop_late_smartctl
statblk.stop_smartctl = stop_smartctl


def refresh():
    return statblk.get_drives_info(output="NAME,SMART", mounted_only=args["mounted_only"], timeout=args["timeout"])


def state():
    return {disk[5:]: {"start_time": task.start_time, "stopped": bool(task.stop), "returncode": task.returncode}
            for disk, task in tasks.items()}


def started():
    """[(disk, pid)] of the stand-ins that have started."""
    log_in.seek(0)
    return [(line.split()[0][5:], int(line.split()[1])) for line in log_in.read().splitlines()]


def alive(pid):
    try:
        os.kill(pid, 0)  # (one that was killed is a zombie until multiCMD reaps it: a few ms, 50 at most)
    except OSError:
        return False
    return True


def alive_disks():
    return sorted({disk for disk, pid in started() if alive(pid)})


def answered_after_the_return():
    """The disks whose stand-in answered after the marker the helper wrote as the refresh returned."""
    answered_in.seek(0)
    lines = answered_in.read().split()
    return sorted(line.rsplit("/", 1)[1] for line in lines[lines.index(RETURNED) + 1:])


RETURNED = "RETURNED"
UNTIL = {
    "gone": lambda: not alive_disks(),
    "started": lambda: len(started()) >= args["disks"],
    None: lambda: False,
}[args["until"]]
result = {}
try:
    rows = refresh()
    returned = time.time()
    answered_out.write(RETURNED + "\n")
    answered_out.flush()
    at_return = state()
    result["alive_at_return"] = alive_disks()
    while True:  # up to `settle` seconds after the return, or until what the test waits for holds
        if UNTIL() or time.time() - returned >= args["settle"]:
            break
        time.sleep(0.01)
    result["alive_settled"] = alive_disks()
    if args["second"]:
        result["alive_before_second"] = alive_disks()
        refresh()
        result["skipped_second"] = sorted(disk[5:] for disk, task in calls[-1].items() if task is None)
    time.sleep(args["after"])
    counts = {}
    for disk, pid in started():
        if alive(pid):
            counts[disk] = counts.get(disk, 0) + 1
    result.update({
        "cells": {row[0]: row[1] for row in rows[1:]}, "deadline": deadlines[-1] if deadlines else None,
        "returned": returned, "at_return": at_return, "after": state(),
        "ran_after": sorted(disk for disk, pid in started()),
        "answered_after": answered_after_the_return(),
        "alive_end": counts, "stop_took": stop_took[0] if stop_took else None})
finally:
    for disk, pid in started():  # each leads its own process group (multiCMD starts it so); its `sleep` is in it
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass
print(json.dumps(result))
