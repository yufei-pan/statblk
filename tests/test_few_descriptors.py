"""The real multiCMD with an open-file limit so low that the smartctl commands of one refresh cannot all start at once
(since multiCMD 1.81 a start waits for a free descriptor): 64 fake disks, a limit of 40. Each case runs
refresh_few_descriptors.py in a process of its own (it lowers the limit, which the test run must keep) and looks at what
every smartctl was doing as the refresh returned, and some seconds later."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# 64 disks against a limit of 40: about 31 smartctl start at once (Python 3.11, measured), so 30 or more wait for one
DISKS, NOFILE = 64, 40
# How long after the refresh returned a start may still finish starting: one that was under way as it returned (its
# process being created, which takes milliseconds) is not a start that waited. A start that waited for a descriptor
# comes when another smartctl ends, which the stand-ins make 1 s after theirs began.
SETTLE = 0.5


def _refresh(tmp_path, **args):
    """The helper's answer for one refresh: args are the helper's (see its docstring), the rest is set here."""
    args.update(root=os.path.dirname(HERE), work=str(tmp_path), disks=DISKS, nofile=NOFILE)
    # the run takes about 2 s; 120 s is for a host busy with other test runs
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


def test_a_start_waiting_for_a_descriptor_at_the_deadline_is_stopped_reads_unknown_and_never_runs(tmp_path):
    # Every smartctl hangs. The ones that started by the deadline (-t 0.5) read TIMEOUT; those that were still
    # waiting for a descriptor are stopped there and read UNKNOWN, and when the hung ones are killed at their own
    # --timeout (freeing their descriptors) they do not start. One that started after the deadline is stopped too.
    answer = _refresh(tmp_path, timeout=0.5, mounted_only=False, hang=True, delay=0, after=1.0)
    never = _never_started(answer)
    after, deadline, cells = answer["after"], answer["deadline"], answer["cells"]
    in_time = {disk for disk, task in after.items() if task["start_time"] is not None and task["start_time"] <= deadline}
    assert in_time
    assert {disk: task["stopped"] for disk, task in answer["at_return"].items()} == {
        disk: task["start_time"] is None or task["start_time"] > deadline for disk, task in after.items()}
    assert {disk: cells[disk] for disk in never} == {disk: "UNKNOWN" for disk in never}
    assert {disk: cells[disk] for disk in in_time} == {disk: "TIMEOUT" for disk in in_time}
    assert set(cells.values()) <= {"TIMEOUT", "UNKNOWN"} and len(cells) == DISKS


def test_with_no_timeout_a_start_still_waiting_when_the_refresh_returns_is_stopped_and_never_runs(tmp_path):
    # -t 0 has no deadline, and -M reads no row, so no smartctl is joined: the refresh returns with the starts that
    # wait still waiting. Each smartctl answers after 1 s, which frees descriptors: 1.69 let the waiting ones start,
    # wave after wave, beside the next refresh's own on the same disk in watch mode.
    answer = _refresh(tmp_path, timeout=0, mounted_only=True, hang=False, delay=1.0, after=2.0)
    _never_started(answer)
    assert answer["cells"] == {} and answer["deadline"] is None
