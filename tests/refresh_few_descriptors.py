"""Not a test: run by test_few_descriptors.py, in a process of its own because it lowers the open-file limit and runs
stand-in smartctl commands. One (or two) real get_drives_info() refresh of many fake disks, each with a stand-in smartctl,
through the real embedded multiCMD: with the limit low only some of the smartctl commands can start at once, and the rest
wait for a free descriptor.

argv[1], a JSON object: root (statblk's directory), work (an empty directory for the stand-ins), disks, nofile (the
open-file limit; null: left as it is), timeout (statblk's -t), mounted_only (-M: no row is read, so no smartctl is
joined), hang (the stand-ins never answer: "silent" ones run `sleep 30`, which multiCMD's --timeout, the time without
output, stops; "chatty" ones print a line every 0.1 s, which it never stops; else they answer PASSED after `delay`
seconds), release (as the refresh ends, kill every stand-in that runs, which frees the descriptors, and give the starts
that wait 0.3 s), delay, settle
(seconds to watch, after the refresh returned, which stand-ins still run), after (seconds more to wait),
unkillable (multiCMD's signals reach nothing, as for a smartctl in uninterruptible I/O: what it stops runs on), second
(a second refresh follows the first, after settle; its start_smartctl is asked which disks it gave no smartctl).
Prints one JSON object: the refresh's rows (cells), the deadline it used (a time.time() value; None at -t 0), when it
returned, each disk's smartctl (start_time, whether it was stopped, return code) as it returned (at_return) and `after`
seconds later (after), the disks whose stand-in ran (each logs its disk and pid when it starts), the disks whose
stand-in answered, how long after the return a stand-in was last seen running (last_alive; null if none was) and the
disks with one running `settle` seconds after it (alive_settled). With `second`: the disks with one running before the second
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
# read through handles opened now: with the open-file limit this low the starts can take every descriptor, and opening a
# file to look at what they did would fail
log_in, answered_in = open(str(log)), open(str(answered))
smartctl = work / "bin" / "smartctl"
# $4 is the disk (`smartctl -n standby -H DISK`); a hung one stays a shell with a `sleep` child, as a smartctl is a
# process of its own (comm "smartctl"), which find_stuck_smartctl looks for
smartctl.write_text("#!/bin/sh\necho \"$4 $$\" >> %s\n" % shlex.quote(str(log)) + (
    "sleep 30\n" if args["hang"] == "silent" else
    "while :; do echo tick; sleep 0.1; done\n" if args["hang"] == "chatty" else
    "sleep %s\necho \"$4\" >> %s\necho 'SMART overall-health self-assessment test result: PASSED'\n" % (
        args["delay"], shlex.quote(str(answered)))))
smartctl.chmod(smartctl.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
names = ["sd%s%s" % (chr(97 + i // 26), chr(97 + i % 26)) for i in range(args["disks"])]
for name in names:
    make_sysfs_block(work, name, size_sectors=8)
redirect_sys_class_block(work, Patch())
statblk.IS_DARWIN = False
statblk.SMARTCTL_PATH = str(smartctl)
if args["timeout"]:
    # with a --timeout the check looks at every smartctl of the host older than it, whatever its disk: not for a test
    statblk.find_stuck_smartctl = lambda older_than, parent=None: set()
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


def stop_smartctl(smart_infos):
    if args["release"]:
        # The rows are read: what runs is killed, as if it ended at last, and its descriptors come free. A start that
        # still waits then begins in the 0.3 s given, unless the refresh stopped it at its deadline (the refresh's own
        # stop of everything left comes next).
        for disk, pid in started():
            try:
                os.killpg(pid, signal.SIGKILL)
            except OSError:
                pass
        time.sleep(0.3)
    return real_stop_smartctl(smart_infos)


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


def answered_disks():
    answered_in.seek(0)
    return sorted(line.rsplit("/", 1)[1] for line in answered_in.read().split())


result = {}
try:
    rows = refresh()
    returned = time.time()
    at_return = state()
    last_alive = None
    while True:  # for `settle` seconds after the return: when was a stand-in last seen running?
        if alive_disks():
            last_alive = time.time() - returned
        if time.time() - returned >= args["settle"]:
            break
        time.sleep(0.01)
    result["last_alive"] = last_alive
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
        "answered_after": answered_disks(),
        "alive_end": counts})
finally:
    for disk, pid in started():  # each leads its own process group (multiCMD starts it so); its `sleep` is in it
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass
print(json.dumps(result))
