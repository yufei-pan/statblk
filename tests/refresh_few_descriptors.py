"""Not a test: run by test_few_descriptors.py, in a process of its own because it lowers the open-file limit. One real
get_drives_info() refresh of many fake disks, each with a stand-in smartctl, through the real embedded multiCMD: with the
limit this low only some of the smartctl commands can start at once, and the rest wait for a free descriptor.

argv[1], a JSON object: root (statblk's directory), work (an empty directory for the stand-ins), disks, nofile (the
open-file limit), timeout (statblk's -t), mounted_only (-M: no row is read, so no smartctl is joined), hang (the
stand-ins never answer: `exec sleep 30`; else they answer PASSED after `delay` seconds), delay, after (seconds to watch
after the refresh returned). Prints one JSON object: the refresh's rows (cells), the deadline it used (a time.time()
value; None at -t 0), when it returned, each disk's smartctl (start_time, whether it was stopped, return code) as it
returned (at_return) and `after` seconds later (after), and the disks whose stand-in ran (each logs its disk when it
starts)."""
import json
import os
import resource
import shlex
import stat
import sys
import time
from pathlib import Path

args = json.loads(sys.argv[1])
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
log = work / "log"
log.write_text("")
smartctl = work / "bin" / "smartctl"
smartctl.write_text("#!/bin/sh\necho \"$4\" >> %s\n" % shlex.quote(str(log)) + (
    "exec sleep 30\n" if args["hang"] else
    "sleep %s\necho 'SMART overall-health self-assessment test result: PASSED'\n" % args["delay"]))
smartctl.chmod(smartctl.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
names = ["sd%s%s" % (chr(97 + i // 26), chr(97 + i % 26)) for i in range(args["disks"])]
for name in names:
    make_sysfs_block(work, name, size_sectors=8)
redirect_sys_class_block(work, Patch())
statblk.IS_DARWIN = False
statblk.SMARTCTL_PATH = str(smartctl)
statblk.find_stuck_smartctl = lambda older_than: set()
statblk.get_blocks = lambda: ["/dev/" + name for name in names]
statblk.is_block_device = lambda p: True
statblk.get_partition_parent_name = lambda p: p
statblk.parseMount = lambda timeout=0, unanswered=None: {}
statblk.get_read_write_rate_throughput_iter = lambda p: iter(lambda: (0, 0), None)

tasks = {}
deadlines = []
real_start_smartctl, real_stop_late_smartctl = statblk.start_smartctl, statblk.stop_late_smartctl


def start_smartctl(*a, **k):
    tasks.update(real_start_smartctl(*a, **k))
    return tasks


def stop_late_smartctl(smart_infos, deadline_wall):
    deadlines.append(deadline_wall)
    return real_stop_late_smartctl(smart_infos, deadline_wall)


statblk.start_smartctl, statblk.stop_late_smartctl = start_smartctl, stop_late_smartctl
rows = statblk.get_drives_info(output="NAME,SMART", mounted_only=args["mounted_only"], timeout=args["timeout"])
returned = time.time()


def state():
    return {disk[5:]: {"start_time": task.start_time, "stopped": bool(task.stop), "returncode": task.returncode}
            for disk, task in tasks.items() if task is not None}


def ran():
    return sorted(line.rsplit("/", 1)[1] for line in log.read_text().split())


at_return = state()
time.sleep(args["after"])
print(json.dumps({"cells": {row[0]: row[1] for row in rows[1:]}, "deadline": deadlines[-1] if deadlines else None,
                  "returned": returned, "at_return": at_return, "after": state(), "ran_after": ran()}))
