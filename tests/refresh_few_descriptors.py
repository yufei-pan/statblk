"""Not a test: run by test_few_descriptors.py, in a process of its own because it lowers the open-file limit and runs
stand-in smartctl commands. One real get_drives_info() refresh of many fake disks, each with a stand-in smartctl, through
the real multiCMD that statblk imports (an installed one of 1.85 or later, else the embedded copy): with the limit low
only some of the smartctl commands can start at once, and the rest wait for a free descriptor.

argv[1], a JSON object: root (statblk's directory), work (an empty directory for the stand-ins), disks, nofile (the
open-file limit), timeout (statblk's -t), mounted_only (-M: no row is read, so no disk gets a smartctl), hang (the
stand-ins never answer: "chatty" ones print a line every 0.1 s, which multiCMD's --timeout, the time without output,
never stops; else they answer PASSED after `delay` seconds), release (once the refresh has returned and its deadline is
RELEASE_AFTER seconds past, or at once where there is no deadline (-t 0), kill every stand-in that runs, which frees the
descriptors), delay, after (seconds to watch after the refresh returned, and after the release: the starts that wait
begin in that time, unless the refresh stopped them at its deadline). Prints one JSON object: the
refresh's rows (cells), the deadline it used (a time.time() value; None at -t 0), when it returned, the disks whose
stand-in the release killed (released: a kill that failed frees no descriptor, so no start that waits could begin and the
run would prove nothing, and the test asks for each stand-in that started by the deadline, not for a count, which a
killed late start could make up), each disk's smartctl
(start_time, whether it was stopped, return code) as it returned (at_return) and `after` seconds later (after), the disks
whose stand-in ran (each logs its disk and pid when it starts), the disks whose stand-in answered after the refresh
returned (answered_after: the helper marks the return in the answers' file, so an answer made before it is not one), and
the disks with a stand-in running as it returned (alive_at_return). Every stand-in is killed, with what it started,
before the helper ends."""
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
# how long past its deadline the release (the case with a deadline) waits to free the descriptors, in seconds: a start that
# the deadline's stop did not stop begins only then, and the test (LATE, 5.0 s, in test_few_descriptors.py) tells that from
# one under way at the deadline, which began 3.3 s after it at the latest, at 1/32 of a CPU (the reasons are there). It
# need only be past LATE: a start the stop did not stop begins at the release or later, and a host's lag only moves the
# release later, so any margin above 0 would tell the two apart. 7.5 s is 2.5 s past LATE, a margin that reads at a glance
# in the failure message (with the stop made a no-op the starts came 7.52 s past the deadline, against LATE 5.0) and costs
# 2.5 s of each run of the deadline case, which takes at least 11.5 s (its 3 s, this, and the 1.0 s watched after the release)
RELEASE_AFTER = 7.5
smartctl = work / "bin" / "smartctl"
# $4 is the disk (`smartctl -n standby -H DISK`)
smartctl.write_text("#!/bin/sh\necho \"$4 $$\" >> %s\n" % shlex.quote(str(log)) + (
    "while :; do echo tick; sleep 0.1; done\n" if args["hang"] == "chatty" else
    "sleep %s\necho \"$4\" >> %s\necho 'SMART overall-health self-assessment test result: PASSED'\n" % (
        args["delay"], shlex.quote(str(answered)))))
smartctl.chmod(smartctl.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
# names no host has, with this process's id in them, so that no stand-in of another run of these tests is on these disks
names = ["statblktest%d-%03d" % (os.getpid(), i) for i in range(args["disks"])]
for name in names:
    make_sysfs_block(work, name, size_sectors=8)
redirect_sys_class_block(work, Patch())
statblk.IS_DARWIN = False
statblk.SMARTCTL_PATH = str(smartctl)
# the check for a smartctl older than --timeout is not what this helper looks at
statblk.find_stuck_smartctl = lambda older_than: set()
statblk.get_blocks = lambda: ["/dev/" + name for name in names]
statblk.is_block_device = lambda p: True
statblk.get_partition_parent_name = lambda p: p
statblk.parseMount = lambda timeout=0, unanswered=None: {}
statblk.get_read_write_rate_throughput_iter = lambda p: iter(lambda: (0, 0), None)

tasks = {}
deadlines = []
real_start_smartctl_on, real_stop_late_smartctl = statblk.start_smartctl_on, statblk.stop_late_smartctl


def start_smartctl_on(*a, **k):
    result = real_start_smartctl_on(*a, **k)
    tasks.update({disk: task for disk, task in result.items() if task is not None})
    return result


def stop_late_smartctl(smart_infos, deadline_wall):
    deadlines.append(deadline_wall)
    return real_stop_late_smartctl(smart_infos, deadline_wall)


statblk.start_smartctl_on, statblk.stop_late_smartctl = start_smartctl_on, stop_late_smartctl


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


def answered_after_the_return():
    """The disks whose stand-in answered after the marker the helper wrote as the refresh returned."""
    answered_in.seek(0)
    lines = answered_in.read().split()
    return sorted(line.rsplit("/", 1)[1] for line in lines[lines.index(RETURNED) + 1:])


RETURNED = "RETURNED"
result = {}
try:
    rows = statblk.get_drives_info(output="NAME,SMART", mounted_only=args["mounted_only"], timeout=args["timeout"])
    returned = time.time()
    answered_out.write(RETURNED + "\n")
    answered_out.flush()
    at_return = state()
    alive_at_return = sorted({disk for disk, pid in started() if alive(pid)})
    released = []
    if args["release"]:
        # The rows are read: what runs is killed, as if it ended at last, and its descriptors come free, once the
        # deadline is well past (a start that comes after it, as these would, is one the deadline's stop did not stop).
        # A start that still waits then begins within `after`, unless the refresh stopped it at its deadline.
        time.sleep(max(0.0, deadlines[-1] + RELEASE_AFTER - time.time()) if deadlines else 0.0)
        for disk, pid in started():
            try:
                os.killpg(pid, signal.SIGKILL)
                released.append(disk)
            except OSError:
                pass
    time.sleep(args["after"])
    result.update({
        "cells": {row[0]: row[1] for row in rows[1:]}, "deadline": deadlines[-1] if deadlines else None,
        "returned": returned, "released": sorted(released), "at_return": at_return, "after": state(),
        "ran_after": sorted(disk for disk, pid in started()),
        "answered_after": answered_after_the_return(), "alive_at_return": alive_at_return})
finally:
    for disk, pid in started():  # each leads its own process group (multiCMD starts it so); its `sleep` is in it
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass
print(json.dumps(result))
