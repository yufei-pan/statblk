"""--check through the real main() and get_drives_info(), with only the commands faked (multiCMD.run_command) and
the host's devices described: on macOS the test Mac's own /dev, mount and diskutil output (tests/macos26.txt).
Each case forces one outcome: what a stopped command, a failed statvfs, a filter or a size read as 0 does to the
exit and the rows."""
import errno
import json
import os

import pytest

import statblk
from fakes import MACOS26_DEV, MACOS26_DISKUTIL, MACOS26_MOUNT, FakeCmdResult

REAL_GET_BLOCKS = statblk.get_blocks  # the tests below replace it
CUT = 124  # multiCMD's return code for a command --timeout stopped
NOT_FOUND = 127  # and for one it did not find
FAILED = 1
DID_NOT_ANSWER = pytest.mark.parametrize("returncode", [CUT, NOT_FOUND, FAILED], ids=["stopped", "not found", "failed"])
EIO = OSError(errno.EIO, "Input/output error")  # statvfs of a failing disk's mount, a dead FUSE or NFS mount
DENIED = PermissionError(errno.EACCES, "Permission denied")  # statvfs under a directory the user cannot search
STATVFS_ERRORS = pytest.mark.parametrize("error", [EIO, DENIED], ids=["EIO", "PermissionError"])


def _cut_line(command, timeout, returncode=CUT):
    return statblk.cut_note(command, timeout, returncode) + "\n"


def _no_row(filters):
    """--check's line when the filters leave the table no data row."""
    return f"Nothing was checked: no row is left to judge after the filters ({filters}).\n"


def _no_value(columns="FSUSE% or SMART"):
    """--check's line when the table has rows but none holds a value in a checked column."""
    return f"Nothing was checked: no row holds a value in {columns}.\n"


def _run_tables(monkeypatch, capsys, argv, run_command, usage=(1000, 350, 650)):
    """main() with `argv`; return (exit, the tables printed, stdout, stderr). usage is what each mount's statvfs
    answers (total, used, avail: 35% used), or an exception that the real get_statvfs_use_size meets, or a function
    that replaces get_statvfs_use_size."""
    tables = []
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda rows, **k: tables.append(rows) or "T")
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than, unreadable=None: set())
    if isinstance(usage, Exception):
        def failing(path):
            raise usage

        monkeypatch.setattr(statblk.os, "statvfs", failing)
    elif callable(usage):
        monkeypatch.setattr(statblk, "get_statvfs_use_size", usage)
    else:
        monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: usage)
    monkeypatch.setattr(statblk.sys, "argv", ["statblk"] + argv)
    code = statblk.main()
    out, err = capsys.readouterr()
    return code or 0, tables, out, err


def _run(monkeypatch, capsys, argv, run_command, usage=(1000, 350, 650)):
    """_run_tables with the tables reduced to the names of the rows printed: (exit, names, stdout, stderr)."""
    code, tables, out, err = _run_tables(monkeypatch, capsys, argv, run_command, usage)
    return code, [row[0] for table in tables for row in table[1:]], out, err


def _smartctl(command, failing, unreadable=None):
    # Every device not named answers PASSED. disk1 to disk3 of the capture are virtual (APFS containers): whether
    # smartctl on a real Mac answers for them is not verified (the test Mac has no smartctl); an UNKNOWN there would
    # make a real --check exit 3 where these tests say 0.
    if unreadable and command.endswith(" " + unreadable):
        return FakeCmdResult(["Unable to detect device type"])  # no verdict: SMART UNKNOWN
    verdict = "FAILED!" if command.endswith(" " + failing) else "PASSED"
    return FakeCmdResult(["SMART overall-health self-assessment test result: " + verdict])


# macOS: the test Mac. disk0 is the physical SSD, with no filesystem and nothing mounted; disk3 is the APFS container
# whose volumes are mounted at / and /System/Volumes/* (disk3s1 and disk3s3 are not mounted).

MAC_NAMES = [d[len("/dev/"):] for d in MACOS26_DEV]
DISK0 = [n for n in MAC_NAMES if n.startswith("disk0")]
DISK3 = [n for n in MAC_NAMES if n.startswith("disk3")]
MOUNTED = ["disk1s1", "disk1s2", "disk1s3", "disk3s1s1", "disk3s2", "disk3s4", "disk3s5", "disk3s6"]  # block devices
DISK0_SIZE_LINE = MACOS26_DISKUTIL.index("   Disk Size:                 500.3 GB (500277792768 Bytes) "
                                         "(exactly 977105064 512-Byte-Units)")
DISKUTIL_STOPS = {  # diskutil stopped: before its first line, inside disk0 before its size, after its last line
    "before its first line": [],
    "in the middle of a device": MACOS26_DISKUTIL[:DISK0_SIZE_LINE],
    "after the last device": MACOS26_DISKUTIL,
}


def _mac(monkeypatch, failing, diskutil=(MACOS26_DISKUTIL, 0), mount=(MACOS26_MOUNT, 0), dev=MACOS26_DEV,
         unreadable=None):
    """The Mac's commands: diskutil and mount as (lines, return code); smartctl fails `failing` and gives no verdict
    for `unreadable`. The function's .given lists the commands it was given."""
    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    monkeypatch.setattr(statblk, "DISKUTIL_PATH", "/usr/sbin/diskutil")
    monkeypatch.setattr(statblk, "MOUNT_PATH", "/sbin/mount")
    monkeypatch.setattr(statblk, "get_blocks", lambda: list(dev))
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p in dev)
    given = []

    def run_command(command, *a, **k):
        given.append(command)
        if "smartctl" in command:
            return _smartctl(command, failing, unreadable)
        if command == "/sbin/mount":
            return FakeCmdResult(*mount)
        assert "diskutil" in command, command
        return FakeCmdResult(*diskutil)
    run_command.given = given
    return run_command


def test_mac_unmounted_failing_disk_is_judged_from_the_real_capture(monkeypatch, capsys):
    # The SSD itself (disk0): no filesystem, nothing mounted, so 1.62 never saw it.
    run = _mac(monkeypatch, "/dev/disk0")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (1, DISK0, "T\n", "")


def test_mac_unmounted_failing_disk_with_no_diskutil_column(monkeypatch, capsys):
    # No column needs diskutil, so it does not run and no size is read: disk0's rows stay, and its SMART is judged.
    run = _mac(monkeypatch, "/dev/disk0")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-o", "NAME,FSUSE%,SMART"], run) == (1, DISK0, "T\n", "")
    assert not [command for command in run.given if "diskutil" in command]


@pytest.mark.parametrize("stop", DISKUTIL_STOPS)
def test_mac_diskutil_stopped_still_shows_the_unmounted_failing_disk(monkeypatch, capsys, stop):
    run = _mac(monkeypatch, "/dev/disk0", diskutil=(DISKUTIL_STOPS[stop], CUT))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (1, DISK0, "T\n", _cut_line("diskutil", 2))


@pytest.mark.parametrize("stop", DISKUTIL_STOPS)
def test_mac_diskutil_stopped_on_a_healthy_mac_is_healthy_and_silent(monkeypatch, capsys, stop):
    # What a stopped diskutil leaves out (SIZE, FSTYPE, LABEL...) is not checked, so nothing is printed.
    run = _mac(monkeypatch, "/dev/none", diskutil=(DISKUTIL_STOPS[stop], CUT))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (0, [], "", "")


def test_mac_healthy_is_silent(monkeypatch, capsys):
    run = _mac(monkeypatch, "/dev/none")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (0, [], "", "")


@pytest.mark.parametrize("argv, expected, err", [
    ([], 3, _cut_line("mount", 2)),  # the filesystems it did not list have no FSUSE%
    (["-x", "FSUSE%"], 0, ""),  # SMART only: every disk is still listed, and none is checked less
    (["-M", "-x", "FSUSE%"], 3, "no row"),  # -M: which disks are mounted is not known, and none is left to judge
], ids=["plain", "SMART only", "-M"])
def test_mac_mount_stopped_on_a_healthy_mac(monkeypatch, capsys, argv, expected, err):
    run = _mac(monkeypatch, "/dev/none", mount=([], CUT))
    err = _no_row("-M") + _cut_line("mount", 2) if err == "no row" else err
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run) == (expected, [], "", err)


@pytest.mark.parametrize("argv", [[], ["-x", "FSUSE%"], ["-F", "-x", "FSUSE%"], ["-o", "NAME,SMART", "-x", "FSUSE%"]],
                         ids=["plain", "SMART only", "-F", "-o NAME,SMART"])
def test_mac_mount_stopped_still_shows_the_failing_disk_of_the_volumes_it_did_not_list(monkeypatch, capsys, argv):
    # The stopped mount lists no volume of disk3, so its mounted volumes come as unmounted rows with its SMART.
    run = _mac(monkeypatch, "/dev/disk3", mount=([], CUT))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run) == (1, DISK3, "T\n", _cut_line("mount", 2))


def test_mac_mount_stopped_hides_a_full_filesystem_as_unknown_not_healthy(monkeypatch, capsys):
    # Every mounted volume is 95% full. With the mount list that is a problem (1); a mount stopped before it
    # listed them cannot say, and 3 is the answer, not 0.
    full = (1000, 950, 50)
    run = _mac(monkeypatch, "/dev/none")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run, usage=full) == (1, MOUNTED, "T\n", "")
    run = _mac(monkeypatch, "/dev/none", mount=([], CUT))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run, usage=full) == (3, [], "", _cut_line("mount", 2))


@DID_NOT_ANSWER
def test_mac_mount_that_did_not_answer_is_unknown_not_healthy(monkeypatch, capsys, returncode):
    # 1.63 counted only a mount the timeout stopped: one that failed or was not found (cron's PATH has no /sbin; see
    # find_command) left the mounts unknown and exited 0, and with -M over a failing disk. (No mount rows, so no
    # statvfs: the stopped case above is the one over a full filesystem.)
    run = _mac(monkeypatch, "/dev/none", mount=([], returncode))
    note = _cut_line("mount", 2, returncode)
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (3, [], "", note)
    run = _mac(monkeypatch, "/dev/disk3", mount=([], returncode))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-M"], run) == (3, [], "", _no_row("-M") + note)


@pytest.mark.parametrize("argv", [["disk3"], ["-v", "zzz"]], ids=["pattern", "inverted pattern"])
def test_mac_diskutil_stopped_with_a_pattern_and_a_failing_disk_is_a_problem(monkeypatch, capsys, argv):
    # A problem beats the unknown a pattern makes of a stopped diskutil, and the note says what was stopped.
    run = _mac(monkeypatch, "/dev/disk3", diskutil=([], CUT))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run) == (1, DISK3, "T\n", _cut_line("diskutil", 2))


def test_mac_diskutil_stopped_with_a_pattern_is_unknown(monkeypatch, capsys):
    # A pattern (not -D) can match a cell diskutil fills, so the rows it keeps are not known.
    run = _mac(monkeypatch, "/dev/none", diskutil=([], CUT))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "disk3"], run) == (3, [], "", _cut_line("diskutil", 2))


def test_mac_formated_only_does_not_judge_a_disk_with_no_filesystem(monkeypatch, capsys):
    # -F is the operator's filter ("formatted only"): the physical SSD has no filesystem type, so it is not checked.
    run = _mac(monkeypatch, "/dev/disk0")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-F"], run) == (0, [], "", "")


def _zero_size(lines, devices):
    """diskutil's lines with a size of 0 Bytes for each of `devices`."""
    zeroed, device = [], None
    for line in lines:
        if line.split(":", 1)[0].strip() == "Device Node":
            device = line.split(":", 1)[1].strip()
        if device in devices and line.split(":", 1)[0].strip() == "Disk Size":
            line = "   Disk Size:                 0 B (0 Bytes) (exactly 0 512-Byte-Units)"
        zeroed.append(line)
    return zeroed


@pytest.mark.parametrize("argv, expected", [([], (0, [], "", "")), (["--show_zero_size_devices"], (1, DISK0, "T\n", ""))],
                         ids=["hidden", "shown"])
def test_mac_disk_whose_size_reads_zero_is_checked_only_when_shown(monkeypatch, capsys, argv, expected):
    # A size diskutil read as 0 hides the device: a known limitation (docs/limitations.md).
    zeroed = _zero_size(MACOS26_DISKUTIL, ["/dev/" + n for n in DISK0])
    run = _mac(monkeypatch, "/dev/disk0", diskutil=(zeroed, 0))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run) == expected


def test_mac_zero_size_whole_disk_is_judged_through_its_partitions(monkeypatch, capsys):
    # Only disk0 reads 0: its partition rows are shown and carry its SMART, so the known limitation (a whole disk
    # of size 0 with no partition row to show) does not apply.
    zeroed = _zero_size(MACOS26_DISKUTIL, ["/dev/disk0"])
    run = _mac(monkeypatch, "/dev/disk0", diskutil=(zeroed, 0))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (1, DISK0[1:], "T\n", "")


# An empty slot (a card reader with no card) has no SMART to read. diskutil says "Disk Size: Not applicable (no
# media)", which reads as a size of 0, so it is hidden and a healthy Mac stays healthy.
EMPTY_SLOT = ["", "   Device Identifier:         disk9", "   Device Node:               /dev/disk9", "",
              "   Disk Size:                 Not applicable (no media)", "   Solid State:               No"]


def test_mac_empty_slot_does_not_make_a_healthy_mac_unknown(monkeypatch, capsys):
    run = _mac(monkeypatch, "/dev/none", diskutil=(MACOS26_DISKUTIL + EMPTY_SLOT, 0), dev=MACOS26_DEV + ["/dev/disk9"],
               unreadable="/dev/disk9")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (0, [], "", "")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "--show_zero_size_devices"], run) == (
        3, ["disk9"], "T\n", "")  # shown, its SMART cannot be read


def test_mac_active_only_keeps_the_rows(monkeypatch, capsys):
    # macOS has no throughput to read, so -A drops nothing there.
    run = _mac(monkeypatch, "/dev/disk3")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-A"], run) == (1, DISK3, "T\n", "")


# diskutil that exits with an error without being stopped: its output may end in the middle of a device.
# disk4 and its partition disk4s1 (unmounted) are the last devices; the output ends after the partition's Device Node
# line, with no File System Personality. After exit 0 that is a partition with no filesystem; after an error exit the
# line may only have been cut off.
DISK4 = ["", "   Device Identifier:         disk4", "   Device Node:               /dev/disk4", "",
         "   Disk Size:                 1.0 TB (1000204886016 Bytes) (exactly 1953525168 512-Byte-Units)", "",
         "   Device Identifier:         disk4s1", "   Device Node:               /dev/disk4s1"]


@pytest.mark.parametrize("returncode, expected", [
    (0, (0, [], "", "")),
    (1, (1, ["disk4", "disk4s1"], "T\n", _cut_line("diskutil", 2, FAILED))),  # a run that is not healthy names it
], ids=["exit 0", "exit 1"])
def test_mac_formated_only_diskutil_exit_decides_whether_the_type_was_read(monkeypatch, capsys, returncode, expected):
    # Only a diskutil that exited 0 answered in full: then disk4s1's blank type was read (no filesystem), and -F drops
    # it with disk4; after an error exit it was not read, so both stay and disk4's SMART is judged.
    run = _mac(monkeypatch, "/dev/disk4", diskutil=(MACOS26_DISKUTIL + DISK4, returncode),
               dev=MACOS26_DEV + ["/dev/disk4", "/dev/disk4s1"])
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-F"], run) == expected


@pytest.mark.parametrize("stop", DISKUTIL_STOPS)
def test_mac_formated_only_with_a_stopped_diskutil_still_shows_the_unformatted_failing_disk(monkeypatch, capsys, stop):
    # diskutil did not answer in full, so disk0's blank type was not read: -F keeps it and its SMART is judged.
    run = _mac(monkeypatch, "/dev/disk0", diskutil=(DISKUTIL_STOPS[stop], CUT))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-F"], run) == (1, DISK0, "T\n", _cut_line("diskutil", 2))


# statvfs fails on the mounted volumes (a dead disk's EIO, a mount the user cannot search): the row stays with no
# size and FSUSE% ERROR, which --check counts as unknown, and the disk's SMART is still judged through the row.

@STATVFS_ERRORS
@pytest.mark.parametrize("timeout", ["0", "2"], ids=["no limit", "in a thread"])
def test_mac_statvfs_error_is_unknown_not_healthy(monkeypatch, capsys, error, timeout):
    run = _mac(monkeypatch, "/dev/none")
    code, tables, out, err = _run_tables(monkeypatch, capsys, ["--check", "-t", timeout], run, usage=error)
    assert (code, out, err) == (3, "T\n", "")
    assert [row[0] for row in tables[0][1:]] == MOUNTED
    assert {row[tables[0][0].index("FSUSE%")] for row in tables[0][1:]} == {"ERROR"}


@STATVFS_ERRORS
@pytest.mark.parametrize("argv", [[], ["-M"], ["-F"]], ids=["plain", "-M", "-F"])
def test_mac_statvfs_error_still_shows_the_failing_disk(monkeypatch, capsys, error, argv):
    # -M and -F drop the whole disk's own row (it is not mounted, or has no type): its SMART comes through its
    # mounted volumes, so a row dropped for their size would hide the failing disk.
    run = _mac(monkeypatch, "/dev/disk3")
    names = {  # disk1's mounted volumes are healthy, but their use was not read: unknown rows beside the problem
        (): ["disk1s1", "disk1s2", "disk1s3"] + DISK3,
        ("-M",): MOUNTED,
        ("-F",): ["disk1s1", "disk1s2", "disk1s3"] + [n for n in DISK3 if n != "disk3"],  # disk3 has no type
    }[tuple(argv)]
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run, usage=error) == (1, names, "T\n", "")


# Linux: sda1 is mounted at /; sdb fails its SMART, and its filesystem sdb1 is not mounted (or, where a case says so,
# mounted at /mnt/b).

LSBLK = [
    'NAME="/dev/sda" SIZE="1073741824" FSTYPE="" UUID="" LABEL="" MODEL="M" SERIAL="S1"',
    'NAME="/dev/sda1" SIZE="1073741824" FSTYPE="ext4" UUID="u1" LABEL="" MODEL="" SERIAL=""',
    'NAME="/dev/sdb" SIZE="1073741824" FSTYPE="" UUID="" LABEL="" MODEL="M" SERIAL="S2"',
    'NAME="/dev/sdb1" SIZE="1073741824" FSTYPE="ext4" UUID="u2" LABEL="" MODEL="" SERIAL=""',
]
LSBLK_STOPPED = {"stopped": ([], CUT), "still running": ([], None, True)}
SDB1_MOUNTED = "101 99 8:17 / /mnt/b rw,relatime - ext4 /dev/sdb1 rw\n"


def _linux(monkeypatch, tmp_path, failing, lsblk=(LSBLK, 0), sdb1_mounted=False):
    mountinfo = tmp_path / "mountinfo"
    mountinfo.write_text("100 99 8:1 / / rw,relatime - ext4 /dev/sda1 rw\n" + (SDB1_MOUNTED if sdb1_mounted else ""))
    monkeypatch.setattr(statblk, "IS_DARWIN", False)
    monkeypatch.setattr(statblk, "MOUNTINFO_PATH", str(mountinfo))
    monkeypatch.setattr(statblk, "get_blocks", lambda: ["/dev/sda", "/dev/sda1", "/dev/sdb", "/dev/sdb1"])
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p.rstrip("0123456789") if p else None)
    monkeypatch.setattr(statblk, "has_sysfs_device", lambda disk: True)
    monkeypatch.setattr(statblk, "read_size", lambda p: 1 << 30)  # what sysfs says when lsblk gave no size
    monkeypatch.setattr(statblk, "read_model_and_serial", lambda p: ("", ""))
    monkeypatch.setattr(statblk, "read_discard_support", lambda p: "N/A")
    monkeypatch.setattr(statblk, "build_symlink_dict", lambda d: {})
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda p: iter(lambda: (0, 0), None))

    def run_command(command, *a, **k):
        if "smartctl" in command:
            return _smartctl(command, failing)
        assert command.startswith("lsblk"), command
        return FakeCmdResult(*lsblk)
    return run_command


@pytest.mark.parametrize("stop", LSBLK_STOPPED)
def test_linux_formated_only_lsblk_stopped_still_shows_the_failing_disk(monkeypatch, capsys, tmp_path, stop):
    # sdb1's FSTYPE comes only from lsblk: not read, so -F keeps sdb and sdb1, and sdb's SMART is judged.
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", lsblk=LSBLK_STOPPED[stop])
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-F"], run) == (
        1, ["sdb", "sdb1"], "T\n", _cut_line("lsblk", 0.5))


def test_linux_formated_only_without_lsblk_still_shows_the_failing_disk(monkeypatch, capsys, tmp_path):
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", lsblk=([], 127))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-F"], run) == (
        1, ["sdb", "sdb1"], "T\n", _cut_line("lsblk", 0.5, NOT_FOUND))


def test_linux_formated_only_without_lsblk_says_why_it_filters_nothing(monkeypatch, capsys, tmp_path):
    # -F needs FSTYPE without showing it: 1.63 kept every unmounted device (its type was not read) and said nothing.
    run = _linux(monkeypatch, tmp_path, "/dev/none", lsblk=([], NOT_FOUND))
    assert _run(monkeypatch, capsys, ["-F", "-o", "NAME,SIZE", "-t", "0.5"], run) == (
        0, ["sda", "sda1", "sdb", "sdb1"], "T\n", _cut_line("lsblk", 0.5, NOT_FOUND))


@pytest.mark.parametrize("stop", LSBLK_STOPPED)
def test_linux_formated_only_lsblk_stopped_on_a_healthy_host_is_healthy_and_silent(monkeypatch, capsys, tmp_path, stop):
    run = _linux(monkeypatch, tmp_path, "/dev/none", lsblk=LSBLK_STOPPED[stop])
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-F"], run) == (0, [], "", "")


@pytest.mark.parametrize("stop", LSBLK_STOPPED)
def test_linux_lsblk_stopped_without_formated_only_is_healthy_and_silent(monkeypatch, capsys, tmp_path, stop):
    # The commonest stop: no -F and no pattern. Sizes come from sysfs, so every row is still there and judged.
    run = _linux(monkeypatch, tmp_path, "/dev/none", lsblk=LSBLK_STOPPED[stop])
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"], run) == (0, [], "", "")


@pytest.mark.parametrize("stop", LSBLK_STOPPED)
def test_linux_lsblk_stopped_without_formated_only_still_shows_the_failing_disk(monkeypatch, capsys, tmp_path, stop):
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", lsblk=LSBLK_STOPPED[stop])
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"], run) == (
        1, ["sdb", "sdb1"], "T\n", _cut_line("lsblk", 0.5))


def test_linux_formated_only_lsblk_answered_drops_the_unformatted_rows(monkeypatch, capsys, tmp_path):
    # The control: lsblk answered, so sda and sdb (no filesystem) go, and sdb1 carries sdb's SMART.
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-F"], run) == (1, ["sdb1"], "T\n", "")


@pytest.mark.parametrize("argv, expected", [
    (["sda"], (3, [], "", _cut_line("lsblk", 0.5))),  # a pattern can match a cell lsblk fills
    (["-D", "sda"], (0, [], "", "")),  # -D matches the device names, which no stopped command can leave out
], ids=["pattern", "-D pattern"])
def test_linux_lsblk_stopped_with_a_pattern(monkeypatch, capsys, tmp_path, argv, expected):
    run = _linux(monkeypatch, tmp_path, "/dev/none", lsblk=([], CUT))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"] + argv, run) == expected


def test_linux_lsblk_stopped_with_a_pattern_and_a_failing_disk_is_a_problem(monkeypatch, capsys, tmp_path):
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", lsblk=([], CUT))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "sdb"], run) == (
        1, ["sdb", "sdb1"], "T\n", _cut_line("lsblk", 0.5))


@DID_NOT_ANSWER
def test_linux_lsblk_that_did_not_answer_with_a_pattern_only_it_could_match_is_unknown(monkeypatch, capsys, tmp_path,
                                                                                      returncode):
    # sdb fails, and only lsblk's FSTYPE of the unmounted sdb1 matches "ext4" for it (sda1's matches through the mount
    # table). 1.63 exited 0 here for a missing or failing lsblk, and 3 for a stopped one.
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", lsblk=([], returncode))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "ext4"], run) == (
        3, [], "", _cut_line("lsblk", 0.5, returncode))
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")  # the control: lsblk answered
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "ext4"], run) == (1, ["sdb1"], "T\n", "")


@pytest.mark.parametrize("argv, expected", [([], (0, [], "", "")), (["--show_zero_size_devices"], (1, ["sdb", "sdb1"], "T\n", ""))],
                         ids=["hidden", "shown"])
def test_linux_disk_whose_size_reads_zero_is_checked_only_when_shown(monkeypatch, capsys, tmp_path, argv, expected):
    # lsblk gave sdb and sdb1 a size of 0: a known limitation (docs/limitations.md).
    lsblk = [line.replace('SIZE="1073741824"', 'SIZE="0"') if "sdb" in line else line for line in LSBLK]
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", lsblk=(lsblk, 0))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"] + argv, run) == expected


def test_linux_zero_size_whole_disk_is_judged_through_its_partition(monkeypatch, capsys, tmp_path):
    # Only sdb reads 0: sdb1's row is shown and carries sdb's SMART (the known limitation needs no partition row).
    lsblk = [line.replace('SIZE="1073741824"', 'SIZE="0"') if 'NAME="/dev/sdb"' in line else line for line in LSBLK]
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", lsblk=(lsblk, 0))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"], run) == (1, ["sdb1"], "T\n", "")


@pytest.mark.parametrize("lsblk", [([], NOT_FOUND), ([], CUT)], ids=["no lsblk", "lsblk stopped"])
def test_linux_failing_disk_whose_sysfs_size_cannot_be_read_is_judged(monkeypatch, capsys, tmp_path, lsblk):
    # With no size from lsblk, sdb's and sdb1's come from sysfs, which no longer answers (the disk is going away): not
    # read is not a size of 0, so the rows stay, SIZE blank, and sdb's SMART is judged (1.63 dropped them, exit 0).
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", lsblk=lsblk)
    monkeypatch.setattr(statblk, "read_size", lambda p: None if "sdb" in p else 1 << 30)
    code, tables, out, err = _run_tables(monkeypatch, capsys, ["--check", "-t", "0.5", "-o", "NAME,SIZE"], run)
    assert (code, out) == (1, "T\n")
    size = tables[0][0].index("SIZE")
    assert [(row[0], row[size]) for row in tables[0][1:]] == [("sdb", ""), ("sdb1", "")]


def test_linux_active_only_judges_a_failing_disk_whose_stat_cannot_be_read(monkeypatch, capsys, tmp_path):
    # -A drops a device read as idle; sdb's stat no longer answers, which is not idle (1.63 read it as 0 B/s, exit 0).
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter",
                        lambda p: iter(lambda: (None, None) if "sdb" in p else (0, 0), None))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-A"], run) == (1, ["sdb", "sdb1"], "T\n", "")


@STATVFS_ERRORS
@pytest.mark.parametrize("timeout", ["0", "2"], ids=["no limit", "in a thread"])
def test_linux_statvfs_error_is_unknown_not_healthy(monkeypatch, capsys, tmp_path, error, timeout):
    run = _linux(monkeypatch, tmp_path, "/dev/none")
    code, tables, out, err = _run_tables(monkeypatch, capsys, ["--check", "-t", timeout], run, usage=error)
    assert (code, out, err) == (3, "T\n", "")
    use = tables[0][0].index("FSUSE%")
    assert [(row[0], row[use]) for row in tables[0][1:]] == [("sda1", "ERROR")]


@STATVFS_ERRORS
@pytest.mark.parametrize("argv", [[], ["-M"], ["-F"]], ids=["plain", "-M", "-F"])
def test_linux_statvfs_error_still_shows_the_failing_disk(monkeypatch, capsys, tmp_path, error, argv):
    # sdb1 is mounted and its statvfs fails. -M and -F drop sdb itself (not mounted, no filesystem type): its SMART
    # comes through sdb1, and a row dropped for its size would hide the failing disk.
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", sdb1_mounted=True)
    names = ["sda1", "sdb", "sdb1"] if not argv else ["sda1", "sdb1"]
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run, usage=error) == (1, names, "T\n", "")


@pytest.mark.parametrize("usage, cell", [(DENIED, "ERROR"), (None, "TIMEOUT")], ids=["error", "hang"])
def test_linux_watch_keeps_an_idle_devices_failed_mount_after_the_first_refresh(monkeypatch, capsys, tmp_path, usage,
                                                                                 cell):
    # Watch mode turns -A on after its first refresh, and every device here reads as idle: sda1's mount row, whose
    # statvfs fails or hangs, stays in the second table (1.63 showed it once).
    run = _linux(monkeypatch, tmp_path, "/dev/none")
    sleeps = []

    def sleep(seconds):
        sleeps.append(seconds)
        if len(sleeps) == 2:
            raise KeyboardInterrupt()

    monkeypatch.setattr(statblk.time, "sleep", sleep)
    code, tables, out, err = _run_tables(monkeypatch, capsys, ["-w", "1", "-t", "2", "-o", "NAME,FSUSE%"], run, usage)
    assert code == 130 and len(tables) == 2
    assert ["sda1", cell] in tables[0] and tables[1][1:] == [["sda1", cell]]


# Each outcome of sdb's smartctl at the refresh's deadline, forced on the fake clock (FakeClock: 1000.0 at the start, so
# with --timeout 2 the deadline is at 1002.0, and it moves only as a join of a task still running waits, or as the
# `lag` the mount's statvfs takes: the loop that reads the rows can run past the deadline). A smartctl that started by
# the deadline is waited for until its own start_time + 2: it reads its answer, or TIMEOUT (still running then, or
# stopped by multiCMD at --timeout, return code 124; a verdict printed before is kept). One that had not started by
# the deadline (start_time None, or after 1002.0) is stopped and reads UNKNOWN. 1.68 read every one still running at
# the deadline TIMEOUT, and one multiCMD had stopped (124) UNKNOWN or TIMEOUT by whether its thread had ended yet.
# The last column is whether the deadline stopped it, before its row was read; the end of the refresh then stops every
# one still running (see end_stop).
PASSED = ["SMART overall-health self-assessment test result: PASSED"]
FAILED_VERDICT = ["SMART overall-health self-assessment test result: FAILED!"]
AT_THE_DEADLINE = [
    # (what sdb's smartctl is, lag, its SMART cell, --check's exit, whether the deadline stopped it)
    pytest.param(dict(stdout=PASSED, start_time=1000.0), 0, "OK", 0, False, id="answered"),
    pytest.param(dict(alive=True, start_time=1000.0), 0, "TIMEOUT", 1, False, id="ran its timeout, still running"),
    pytest.param(dict(alive=True, start_time=900.0), 0, "TIMEOUT", 1, False, id="stuck long ago, still running"),
    pytest.param(dict(alive=True, start_time=1001.5), 0, "TIMEOUT", 1, False, id="started late, ran its timeout, still running"),
    pytest.param(dict(alive=True, start_time=1001.5, ends_at=1003.0, stdout=PASSED), 0, "OK", 0, False,
                 id="started late, answered within its own timeout"),
    pytest.param(dict(alive=True, start_time=1001.5, ends_at=1003.2, stdout=PASSED), 3, "OK", 0, False,
                 id="started late, rows read 1 s past the deadline, answered within its own timeout"),
    pytest.param(dict(alive=True, start_time=1001.5), 3, "TIMEOUT", 1, False,
                 id="started late, rows read 1 s past the deadline, ran its timeout"),
    pytest.param(dict(returncode=CUT, start_time=1000.0), 0, "TIMEOUT", 1, False, id="stopped by --timeout (124)"),
    pytest.param(dict(returncode=CUT, start_time=1000.0, stdout=PASSED), 0, "OK", 0, False,
                 id="verdict printed, then stopped (124)"),
    pytest.param(dict(returncode=CUT, start_time=1000.0, stdout=FAILED_VERDICT), 0, "FAILED!", 1, False,
                 id="failing verdict printed, then stopped (124)"),
    pytest.param(dict(alive=True, start_time=None), 0, "UNKNOWN", 3, True, id="never started"),
    pytest.param(dict(alive=True, start_time=None), 3, "UNKNOWN", 3, True, id="never started, rows read 1 s past the deadline"),
    pytest.param(dict(alive=True, start_time=1002.5), 3, "UNKNOWN", 3, True, id="started after the deadline"),
]


@pytest.fixture
def end_stop(monkeypatch):
    """{disk: whether its smartctl was stopped} as the end-of-refresh stop (stop_smartctl, which stops every one still
    running) began: what the deadline's stop (stop_late_smartctl) did alone. Filled when that stop runs."""
    flags = {}
    real_stop_smartctl = statblk.stop_smartctl

    def stop_smartctl(smart_infos):
        flags.update({disk: task.stop for disk, task in smart_infos.items() if task is not None})
        return real_stop_smartctl(smart_infos)
    monkeypatch.setattr(statblk, "stop_smartctl", stop_smartctl)
    return flags


def _at_the_deadline(monkeypatch, tmp_path, clock, task, lag):
    """_linux, with sdb's smartctl as FakeCmdResult(**task) on the clock, and the sda1 mount's statvfs taking `lag`
    seconds on it: (run_command, the statvfs fake, sdb's smartctl)."""
    healthy = _linux(monkeypatch, tmp_path, "/dev/none")
    sdb = FakeCmdResult(clock=clock, **task)

    def run_command(command, *a, **k):
        if "smartctl" in command and command.endswith(" /dev/sdb"):
            return sdb
        return healthy(command, *a, **k)

    def statvfs(mountpoint, *a, **k):
        clock.now += lag
        return 1000, 350, 650
    return run_command, statvfs, sdb


@pytest.mark.parametrize("task, lag, cell, exit_status, stopped", AT_THE_DEADLINE)
def test_check_linux_smartctl_at_the_deadline(monkeypatch, capsys, tmp_path, clock, end_stop, task, lag, cell,
                                              exit_status, stopped):
    run, statvfs, sdb = _at_the_deadline(monkeypatch, tmp_path, clock, task, lag)
    expected = (exit_status, ["sdb", "sdb1"], "T\n", "") if exit_status else (0, [], "", "")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run, usage=statvfs) == expected
    assert end_stop["/dev/sdb"] is stopped
    _end_stopped_if_it_ran(sdb, stopped)


def _end_stopped_if_it_ran(task, stopped_by_the_deadline):
    """The end of the refresh stops every smartctl still running (the fake ends once joined stopped) and waits for it,
    STOP_SMARTCTL_WAIT at most; one that ended on its own is not stopped, and not waited for."""
    assert task.stop is (stopped_by_the_deadline or bool(task.stopped_joins))
    assert task.stopped_joins in ([], [pytest.approx(statblk.STOP_SMARTCTL_WAIT)])


@pytest.mark.parametrize("task, lag, cell, exit_status, stopped", AT_THE_DEADLINE)
def test_get_drives_info_linux_smartctl_at_the_deadline(monkeypatch, tmp_path, clock, end_stop, task, lag, cell,
                                                        exit_status, stopped):
    run, statvfs, sdb = _at_the_deadline(monkeypatch, tmp_path, clock, task, lag)
    monkeypatch.setattr(statblk.multiCMD, "run_command", run)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than, unreadable=None: set())
    monkeypatch.setattr(statblk, "get_statvfs_use_size", statvfs)
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert {name: value for name, value in rows[1:]} == {"sda": "OK", "sda1": "OK", "sdb": cell, "sdb1": cell}
    assert end_stop["/dev/sdb"] is stopped
    _end_stopped_if_it_ran(sdb, stopped)


def test_get_drives_info_waits_for_a_smartctl_that_started_in_time_until_its_own_timeout(monkeypatch, tmp_path, clock):
    # sdb started at 1001.9, 0.1 s before the deadline: waited for until 1003.9, not 1002.0; the second join is the rest
    run, statvfs, sdb = _at_the_deadline(monkeypatch, tmp_path, clock, dict(alive=True, start_time=1001.9), 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", run)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than, unreadable=None: set())
    monkeypatch.setattr(statblk, "get_statvfs_use_size", statvfs)
    statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert sdb.join_timeouts == [2.0, pytest.approx(1.9)] and clock.now == pytest.approx(1003.9)


def test_smartctl_not_started_by_the_deadline_is_stopped_for_every_disk_at_the_deadline(monkeypatch, tmp_path, clock,
                                                                                         end_stop):
    # sda hangs (started in time) and sdb waits for a descriptor: when sda's wait ends at the deadline, sdb's start
    # is stopped, before sdb's own row is read (its join sees it stopped), not at the end of the refresh.
    healthy = _linux(monkeypatch, tmp_path, "/dev/none")
    sda = FakeCmdResult(alive=True, start_time=1000.0, clock=clock)
    sdb = FakeCmdResult(alive=True, start_time=None, clock=clock)

    def run_command(command, *a, **k):
        if "smartctl" in command:
            return sda if command.endswith(" /dev/sda") else sdb
        return healthy(command, *a, **k)
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than, unreadable=None: set())
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: (1000, 350, 650))
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert {name: value for name, value in rows[1:]} == {"sda": "TIMEOUT", "sda1": "TIMEOUT", "sdb": "UNKNOWN",
                                                         "sdb1": "UNKNOWN"}
    assert end_stop == {"/dev/sda": False, "/dev/sdb": True}  # the deadline stopped sdb's start, not sda's smartctl
    assert not sda.stop_at_join and sdb.stop_at_join is True
    assert sda.stop and sdb.stop  # the end of the refresh stops every one still running
    _end_stopped_if_it_ran(sda, False)  # and waits for it: sda still ran. sdb's join, already stopped, ended it


UNREAD_ROWS = [  # how sdb's row is left out, and the rows that are read
    pytest.param(dict(mounted_only=True), ["sda1"], id="-M"),
    pytest.param(dict(filter_patterns=["sda"], match_devname_only=True), ["sda", "sda1"], id="-D"),
]


UNREAD_SMARTCTL = [  # sdb's smartctl as the refresh ends, and whether the refresh stops it (the deadline is at 1002.0)
    pytest.param(dict(alive=True, start_time=None), True, id="still waiting to start"),
    pytest.param(dict(alive=True, start_time=999.0), True, id="started before the deadline, still running"),
    pytest.param(dict(alive=True, start_time=1002.5), True, id="started after the deadline"),
    pytest.param(dict(stdout=PASSED, start_time=1000.0), False, id="ended"),
]


@pytest.mark.parametrize("filters, names", UNREAD_ROWS)
@pytest.mark.parametrize("timeout", [2, 0])
@pytest.mark.parametrize("task, stopped", UNREAD_SMARTCTL)
def test_the_refresh_stops_the_smartctl_of_a_disk_whose_row_is_not_read_if_it_still_runs(monkeypatch, tmp_path, clock,
                                                                                         timeout, filters, names, task,
                                                                                         stopped):
    # -M (mounted only) or a -D pattern leaves out sdb: nobody joins its smartctl, and what still runs or waits to start
    # as the refresh ends would run on beside the next refresh's own in watch mode, whatever the --timeout (1.70 stopped
    # only a start that waited, 1.69 only with a --timeout). One that ended is not stopped. sda's answered.
    healthy = _linux(monkeypatch, tmp_path, "/dev/none")
    unread = FakeCmdResult(clock=clock, **task)
    running = FakeCmdResult(PASSED, start_time=1000.0, clock=clock)

    def run_command(command, *a, **k):
        if "smartctl" in command:
            return unread if command.endswith(" /dev/sdb") else running
        return healthy(command, *a, **k)
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than, unreadable=None: set())
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: (1000, 350, 650))
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=timeout, **filters)
    assert [row[0] for row in rows[1:]] == names
    assert unread.stop is stopped and not running.stop and unread.join_timeouts == []
    # and waits for the one it stopped (stop_smartctl) and records its disk, for the next refresh's start
    assert unread.stopped_joins == ([pytest.approx(statblk.STOP_SMARTCTL_WAIT)] if stopped else [])
    assert statblk._STOPPED_SMARTCTL == ({os.path.realpath("/dev/sdb")} if stopped else set())


def test_the_deadline_runs_on_the_monotonic_clock_and_a_start_is_compared_on_the_wall_clock(monkeypatch, tmp_path,
                                                                                            clock, end_stop):
    # FakeClock: the wall clock reads 1000.0 and the monotonic one 400.0, so with --timeout 2 the deadline is 402.0
    # monotonic and 1002.0 wall, and a Task.start_time (wall) of 1001.9 is 0.1 s before it. The mount's statvfs takes
    # 0.5 s, so sdb's row is read 1.5 s before the deadline and its smartctl is waited for until 1001.9 + 2 = 1003.9.
    # Either clock read where the other was meant is 600 s off: a deadline from time() gives the mount's statvfs a
    # 602 s wait (and sdb's first join 601.5 s); a deadline_wall from monotonic() makes 1001.9 a start after it, so sdb
    # is stopped and reads UNKNOWN; smartctl_cell's join on monotonic() makes sdb's second join 601.9 s.
    healthy = _linux(monkeypatch, tmp_path, "/dev/none")
    sdb = FakeCmdResult(alive=True, start_time=1001.9, clock=clock)
    statvfs_waits = []

    def run_command(command, *a, **k):
        if "smartctl" in command and command.endswith(" /dev/sdb"):
            return sdb
        return healthy(command, *a, **k)

    def statvfs(mountpoint, timeout=None):
        statvfs_waits.append(timeout)
        clock.now += 0.5
        return 1000, 350, 650
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than, unreadable=None: set())
    monkeypatch.setattr(statblk, "get_statvfs_use_size", statvfs)
    assert clock.time() == 1000.0 and clock.monotonic() == 400.0
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert {name: value for name, value in rows[1:]} == {"sda": "OK", "sda1": "OK", "sdb": "TIMEOUT", "sdb1": "TIMEOUT"}
    assert statvfs_waits == [2.0]
    assert sdb.join_timeouts == [pytest.approx(1.5), pytest.approx(1.9)] and clock.now == pytest.approx(1003.9)
    # It started before the deadline, so the deadline does not stop it (a stop makes multiCMD kill a running smartctl:
    # a real run would read UNKNOWN, and the fake's flag changes nothing); the end of the refresh stops it, as it still runs.
    assert end_stop["/dev/sdb"] is False and sdb.stop
    _end_stopped_if_it_ran(sdb, False)


def test_two_stuck_disks_do_not_add_up_the_rows_end_by_the_deadline_plus_one_timeout_and_the_stop_waits_once(
        monkeypatch, tmp_path, clock, end_stop):
    # sda hangs from 1000.0 and sdb from 1001.9 (it waited for a descriptor): both started by the deadline (1002.0),
    # so each is waited for until its own start + 2, not one after the other. The rows are read by 1003.9, within the
    # deadline plus one --timeout (1004.0); waiting a --timeout for each, one after the other, would end it at 1006.0.
    # They are stuck (no signal reaches them: uninterruptible I/O), so the refresh's end stop then waits for them as long
    # as it may, STOP_SMARTCTL_WAIT, once for both (the join of the second gets what is left: none), not once each: the
    # refresh returns by the deadline plus one --timeout plus STOP_SMARTCTL_WAIT (1006.5), where a wait each would end it
    # at 1008.9. The bound the code keeps is that sum, not the deadline plus one --timeout alone (the README's `-t` row
    # says so).
    healthy = _linux(monkeypatch, tmp_path, "/dev/none")
    sda = FakeCmdResult(alive=True, start_time=1000.0, clock=clock, unkillable=True)
    sdb = FakeCmdResult(alive=True, start_time=1001.9, clock=clock, unkillable=True)

    def run_command(command, *a, **k):
        if "smartctl" in command:
            return sda if command.endswith(" /dev/sda") else sdb
        return healthy(command, *a, **k)
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than, unreadable=None: set())
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: (1000, 350, 650))
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert {name: value for name, value in rows[1:]} == {"sda": "TIMEOUT", "sda1": "TIMEOUT", "sdb": "TIMEOUT",
                                                         "sdb1": "TIMEOUT"}
    assert sda.first_stopped_join_at == pytest.approx(1003.9) and sda.first_stopped_join_at <= 1004.0  # the rows' end
    assert sda.join_timeouts == [2.0, 0.0] and sdb.join_timeouts == [0.0, pytest.approx(1.9)]
    assert end_stop == {"/dev/sda": False, "/dev/sdb": False}  # neither started after the deadline: it stopped neither
    assert sda.stop and sdb.stop  # the end of the refresh stops them, as they still run
    # and waits for them once: sda's join takes the whole wait, sdb's what is left, and neither ends
    assert sda.stopped_joins == [pytest.approx(statblk.STOP_SMARTCTL_WAIT)] and sdb.stopped_joins == [0.0]
    assert sda.is_alive() and sdb.is_alive()
    assert clock.now == pytest.approx(1003.9 + statblk.STOP_SMARTCTL_WAIT) and clock.now <= 1004.0 + statblk.STOP_SMARTCTL_WAIT
    assert set(statblk._STOPPED_SMARTCTL) == {os.path.realpath("/dev/sda"), os.path.realpath("/dev/sdb")}  # both recorded


# The cut rule, one case per cell, through the real get_drives_info: a healthy host whose command --timeout stopped
# before it printed anything. A stopped command hides a checked column from the check only where its answer is that
# column's input: macOS's mount lists the mounted filesystems (their FSUSE%, and with -M the rows that carry the SMART),
# and a pattern that is not -D matches any cell a command fills. Everything else is shown blank and judged as before.

CUT_PATTERN = "sd|disk"  # matches a row of the Linux fixture (sda) and of the Mac's capture (disk0), so a pattern keeps rows
CUT_FLAGS = {
    "plain": [], "-M": ["-M"], "-F": ["-F"], "-F -M": ["-F", "-M"],
    "pattern": [CUT_PATTERN], "-D pattern": ["-D", CUT_PATTERN], "-M pattern": ["-M", CUT_PATTERN],
}
# what a stopped macOS mount leaves no row of: -M drops every device when nothing is listed as mounted
CUT_NO_ROW = {"-M": "-M", "-F -M": "-M, -F", "-M pattern": "a pattern, -M"}
CUT_COLUMNS = {  # the checked columns shown, and the -x that leaves them
    "FSUSE%": ["-x", "SMART"], "SMART": ["-x", "FSUSE%"], "both": [],
}
_PATTERNS = {"pattern", "-M pattern"}
_CUT_COUNTS = {  # command, checked columns shown: the flag sets under which the cut makes a healthy run exit 3
    ("mount", "FSUSE%"): set(CUT_FLAGS),
    ("mount", "SMART"): {"-M", "-F -M"} | _PATTERNS,
    ("diskutil", "FSUSE%"): _PATTERNS,
    ("diskutil", "SMART"): _PATTERNS,
    ("lsblk", "FSUSE%"): _PATTERNS,
    ("lsblk", "SMART"): _PATTERNS,
}
for _command in ("mount", "diskutil", "lsblk"):
    _CUT_COUNTS[(_command, "both")] = _CUT_COUNTS[(_command, "FSUSE%")] | _CUT_COUNTS[(_command, "SMART")]


@DID_NOT_ANSWER
@pytest.mark.parametrize("flags", CUT_FLAGS)
@pytest.mark.parametrize("columns", CUT_COLUMNS)
@pytest.mark.parametrize("command", ["mount", "diskutil", "lsblk"])
def test_check_cut_rule_cell(monkeypatch, capsys, tmp_path, command, columns, flags, returncode):
    # One rule however the command did not answer: stopped by --timeout, not found or failed (1.63 counted only a stop).
    if command == "lsblk":
        run = _linux(monkeypatch, tmp_path, "/dev/none", lsblk=([], returncode))
    elif command == "mount":
        run = _mac(monkeypatch, "/dev/none", mount=([], returncode))
    else:
        run = _mac(monkeypatch, "/dev/none", diskutil=([], returncode))
    argv = ["--check", "-t", "0.5"] + CUT_COLUMNS[columns] + CUT_FLAGS[flags]
    note = _no_row(CUT_NO_ROW[flags]) if command == "mount" and flags in CUT_NO_ROW else ""
    if command == "mount" and columns == "FSUSE%" and flags not in CUT_NO_ROW:
        note = _no_value("FSUSE%")  # the mount listed nothing, so no row has a FSUSE% to judge (1.65 said nothing)
    expected = ((3, [], "", note + _cut_line(command, 0.5, returncode)) if flags in _CUT_COUNTS[(command, columns)]
                else (0, [], "", ""))
    assert _run(monkeypatch, capsys, argv, run) == expected


# A --check that can judge nothing: no checked column (-x leaves out both FSUSE% and SMART, which is also the only way
# to leave no valid output field), or no data row in the table, whatever the filters or their patterns are: the table
# decides, not a probe of the patterns (-v '.+' keeps no row, since NAME is never blank; -v '^$' keeps none from the
# fixture's default columns, where every row has an empty cell, which a real host's fully filled row would not have;
# -v '^$|a' keeps rows with narrower columns). 1.64 printed nothing and exited 0, over a failing disk too; it could not
# tell, so 3, with why on stderr.

NOTHING_X = "Nothing was checked: -x leaves out both FSUSE% and SMART; leave one in.\n"
NOTHING_DEVICES = "Nothing was checked: no block device is listed or shown.\n"
NO_VALID_FIELD = "Ignoring invalid output field: FOO.\nNo valid output fields specified.\n"


# in the default columns every Linux fixture row has an empty cell (LABEL is blank on all four), and NAME is never empty
@pytest.mark.parametrize("argv, err", [
    (["-v"], _no_row("-v")),  # nothing to invert
    (["-D", "-v"], _no_row("-v")),  # -D with no pattern is no filter
    (["-v", "0"], _no_row("-v")),  # a trailing 0 is neither a pattern nor a watch
    (["-v", ""], _no_row("-v, a pattern")),  # as `-v "$SKIP"` gives when SKIP is empty: matches every cell
    (["-v", ".*"], _no_row("-v, a pattern")),
    (["-v", ".+"], _no_row("-v, a pattern")),  # needs a character: NAME has one, so every row is out (1.65 build: exit 0)
    (["-v", "."], _no_row("-v, a pattern")),
    (["-v", "^$"], _no_row("-v, a pattern")),  # an empty cell: every fixture row has one, so every row is out (not so on every host; 1.65 build: exit 0)
    (["-v", "$"], _no_row("-v, a pattern")),  # searched, not matched: an end anchor matches every cell
    (["-v", "sdb", ""], _no_row("-v, a pattern")),  # one empty pattern among others: the alternation matches everything
    (["-D", "-v", ""], _no_row("-v, a -D pattern")),  # -D matches device names: the same
    (["-D", "-v", "."], _no_row("-v, a -D pattern")),  # (1.65 build: exit 0)
    (["zzz"], _no_row("a pattern")),  # a typo, a disk that is gone: no row to judge (1.64: exit 0)
    (["-D", "zzz"], _no_row("a -D pattern")),
    (["-F", "zzz"], _no_row("a pattern, -F")),
    (["-x", "FSUSE%,SMART"], NOTHING_X),
    (["-x", "smart, fsuse%", "-o", "NAME,SIZE"], NOTHING_X),
    (["-x", "FSUSE%,SMART", "-o", "foo"], NO_VALID_FIELD + NOTHING_X),
    (["-v", "-x", "FSUSE%,SMART"], NOTHING_X + _no_row("-v")),
], ids=["-v", "-D -v", "-v 0", "-v empty", "-v .*", "-v .+", "-v .", "-v ^$", "-v $", "-v pattern and empty",
        "-D -v empty", "-D -v .", "pattern matching nothing", "-D pattern matching nothing", "-F pattern", "-x both",
        "-x both -o", "no valid field", "both reasons"])
def test_linux_check_that_can_judge_nothing_could_not_tell(monkeypatch, capsys, tmp_path, argv, err):
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")  # sdb fails its SMART
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"] + argv, run) == (3, [], "", err)


@pytest.mark.parametrize("argv, expected", [
    (["-v", "sdb"], (0, [], "", "")),  # the operator's own pattern leaves the failing disk out: sda and sda1 are judged
    (["sda"], (0, [], "", "")),
    (["-D", "-v", "sdb"], (0, [], "", "")),
    (["-x", "SMART"], (0, [], "", "")),
    (["-x", "FSUSE%"], (1, ["sdb", "sdb1"], "T\n", "")),
], ids=["-v pattern", "pattern", "-D -v pattern", "-x SMART", "-x FSUSE%"])
def test_linux_check_that_judges_something_is_as_before(monkeypatch, capsys, tmp_path, argv, expected):
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"] + argv, run) == expected


@pytest.mark.parametrize("argv, expected", [
    (["-D", "^sdb$"], (1, ["sdb"], "T\n", "")),  # the disk by the name NAME shows (1.65: no row, exit 3)
    (["-D", "^sdb"], (1, ["sdb", "sdb1"], "T\n", "")),  # the disk and its partition (1.65: no row, exit 3)
    (["-D", "^/dev/sdb$"], (1, ["sdb"], "T\n", "")),  # the path, as in 1.65
    (["-D", "-v", "^sdb"], (0, [], "", "")),  # sda and sda1 are judged (1.65 kept sdb too, since no path starts so)
    (["-D", "-v", "^sd"], (3, [], "", _no_row("-v, a -D pattern"))),  # 1.65 kept every row and exited 1
], ids=["-D ^sdb$", "-D ^sdb", "-D path", "-D -v ^sdb", "-D -v ^sd"])
def test_linux_check_devname_pattern_matches_the_name_shown(monkeypatch, capsys, tmp_path, argv, expected):
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")  # sdb fails its SMART
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"] + argv, run) == expected


@pytest.mark.parametrize("failing, expected", [
    ("/dev/sdb", (1, ["sdb1"], "T\n", "")),
    ("/dev/none", (0, [], "", "")),
], ids=["failing disk", "healthy"])
def test_linux_check_v_pattern_that_matches_an_empty_cell_or_more_keeps_the_rows_without_one(monkeypatch, capsys, tmp_path,
                                                                                         failing, expected):
    # -o NAME,SMART,FSUSE% leaves one empty cell (FSUSE% of a whole disk) on two rows, sda and sdb, so `^$|a` drops them
    # and every row with an "a"; sdb1 (mounted, no "a" in its cells) stays and is judged. A probe that asked the
    # pattern whether it matches "" and "a" called this "nothing was checked" (the 1.65 build, a false 3).
    run = _linux(monkeypatch, tmp_path, failing, sdb1_mounted=True)
    argv = ["--check", "-t", "0.5", "-o", "NAME,SMART,FSUSE%", "-v", "^$|a"]
    assert _run(monkeypatch, capsys, argv, run) == expected


# A row whose checked cells are all blank is not judged: an unmounted loop, zram or device-mapper device has no mount
# (FSUSE%) and no SMART. 1.65 counted such a row healthy, so a host whose table held only such rows exited 0 with
# nothing judged (and so did -x SMART with nothing mounted). A host with real disks beside them is judged by its disks.

VIRTUAL = ["/dev/dm-0", "/dev/loop0", "/dev/zram0"]
VIRTUAL_NAMES = ["vg-lv", "loop0", "zram0"]
LOOP0_MOUNTED = "102 99 7:0 / /mnt/img rw,relatime - ext4 /dev/loop0 rw\n"


def _virtual(monkeypatch, tmp_path, failing="/dev/none", disks=False, mountinfo="", smart=None):
    """_linux's host with VIRTUAL devices (no SMART), and its disks (sda, sdb) too when `disks`; `mountinfo` replaces
    its mount table (nothing mounted by default); `smart` is what every disk's smartctl answers, if not _linux's."""
    run = _linux(monkeypatch, tmp_path, failing)
    disk_devices = ["/dev/sda", "/dev/sda1", "/dev/sdb", "/dev/sdb1"] if disks else []
    monkeypatch.setattr(statblk, "get_blocks", lambda: VIRTUAL + disk_devices)
    monkeypatch.setattr(statblk, "has_sysfs_device", lambda disk: os.path.basename(disk).startswith("sd"))
    monkeypatch.setattr(statblk, "get_mapper_path", lambda d: "/dev/mapper/vg-lv" if d == "/dev/dm-0" else d)
    (tmp_path / "mountinfo").write_text(mountinfo)
    if smart is None:
        return run

    def run_smart(command, *a, **k):
        return FakeCmdResult([smart]) if "smartctl" in command else run(command, *a, **k)
    return run_smart


@pytest.mark.parametrize("argv, err", [
    ([], _no_value()),
    (["-P"], _no_value()),  # nothing mounted: -P adds no row
    (["-x", "SMART"], _no_value("FSUSE%")),
    (["-x", "FSUSE%"], _no_value("SMART")),
    (["-D", "^loop|^zram"], _no_value()),
], ids=["plain", "-P", "-x SMART", "-x FSUSE%", "-D pattern"])
def test_linux_check_of_rows_with_no_value_could_not_tell(monkeypatch, capsys, tmp_path, argv, err):
    run = _virtual(monkeypatch, tmp_path)
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"] + argv, run) == (3, [], "", err)


@pytest.mark.parametrize("flag", ["-j", "-J"])
def test_linux_check_of_rows_with_no_value_prints_what_a_healthy_one_does(monkeypatch, capsys, tmp_path, flag):
    run = _virtual(monkeypatch, tmp_path)
    code, names, out, err = _run(monkeypatch, capsys, ["--check", "-t", "0.5", flag], run)
    assert (code, names, err) == (3, [], _no_value())
    assert json.loads(out) == ([statblk.ALL_OUTPUT_FIELDS] if flag == "-j" else [])


@pytest.mark.parametrize("usage, expected", [
    ((1000, 350, 650), (0, [], "", "")),
    ((1000, 950, 50), (1, ["loop0"], "T\n", "")),
], ids=["healthy", "full"])
def test_linux_check_of_a_mounted_virtual_device_judges_its_use(monkeypatch, capsys, tmp_path, usage, expected):
    # loop0 is mounted: its FSUSE% is a value, so the run judged it, whatever the other rows hold.
    run = _virtual(monkeypatch, tmp_path, mountinfo=LOOP0_MOUNTED)
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"], run, usage=usage) == expected


@pytest.mark.parametrize("failing, argv, expected", [
    ("/dev/none", [], (0, [], "", "")),  # the disks are judged: virtual devices beside them change nothing
    ("/dev/sdb", [], (1, ["sdb", "sdb1"], "T\n", "")),
    ("/dev/none", ["-x", "FSUSE%"], (0, [], "", "")),
    ("/dev/none", ["-x", "SMART"], (3, [], "", _no_value("FSUSE%"))),  # nothing mounted: no FSUSE% anywhere
    ("/dev/sdb", ["-D", "-v", "^sd"], (3, [], "", _no_value())),  # the pattern leaves only the virtual devices
    ("/dev/sda", ["-D", "-v", "^sda|^loop|^zram|^vg"], (0, [], "", "")),  # the failing sda is left out by its name (1.65 kept it: exit 1)
], ids=["healthy", "failing disk", "-x FSUSE%", "-x SMART", "-D -v ^sd", "-D -v sda"])
def test_linux_check_of_disks_beside_virtual_devices(monkeypatch, capsys, tmp_path, failing, argv, expected):
    run = _virtual(monkeypatch, tmp_path, failing, disks=True)
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"] + argv, run) == expected


@pytest.mark.parametrize("smart", [
    "Device is in STANDBY mode, exit(2)",
    "Device is in STANDBY BY TIMER mode, exit(2)",  # a spun-down SAS disk (1.66: UNKNOWN, exit 3)
    "Device is in LOW POWER mode, exit(2)",
], ids=["ATA", "SAS standby by timer", "SAS low power"])
def test_linux_check_of_a_disk_in_standby_judged_it(monkeypatch, capsys, tmp_path, smart):
    # STANDBY is smartctl's answer (the disk is spun down, checked when next awake): a value, so the run is healthy.
    run = _virtual(monkeypatch, tmp_path, disks=True, smart=smart)
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"], run) == (0, [], "", "")
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-x", "SMART"], run) == (3, [], "", _no_value("FSUSE%"))


def test_mac_check_of_rows_with_no_value_could_not_tell(monkeypatch, capsys):
    # -x SMART leaves FSUSE% alone to judge, and disk0 (the SSD) and its slices are not mounted (1.65: exit 0).
    run = _mac(monkeypatch, "/dev/disk0")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-x", "SMART", "-D", "^/dev/disk0"], run) == (
        3, [], "", _no_value("FSUSE%"))
    # the control: disk3's volumes are mounted, so their FSUSE% is judged
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-x", "SMART", "-D", "^/dev/disk3"], run) == (0, [], "", "")


def _sysfs_block(monkeypatch, listing):
    """The real get_blocks(), with /sys/class/block listing `listing`: a list of entries, or an OSError to raise."""
    real_listdir = os.listdir

    def listdir(path):
        if path != "/sys/class/block":
            return real_listdir(path)
        if isinstance(listing, Exception):
            raise listing
        return listing

    monkeypatch.setattr(statblk, "get_blocks", REAL_GET_BLOCKS)
    monkeypatch.setattr(statblk.os, "listdir", listdir)


@pytest.mark.parametrize("listing", [[], FileNotFoundError(errno.ENOENT, "No such file or directory"), DENIED],
                         ids=["empty", "missing", "not readable"])
def test_linux_check_on_a_host_that_lists_no_block_device_could_not_tell(monkeypatch, capsys, tmp_path, listing):
    # No /sys/class/block (a container with no sysfs, a chroot) or one that lists nothing: no row, so nothing was
    # checked. 1.64 and the 1.65 build exited 0; the table rule settles it.
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")
    _sysfs_block(monkeypatch, listing)
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"], run) == (3, [], "", NOTHING_DEVICES)


def test_linux_check_with_a_filter_on_a_host_that_lists_no_block_device_names_the_filter(monkeypatch, capsys, tmp_path):
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")
    _sysfs_block(monkeypatch, [])
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-M"], run) == (3, [], "", _no_row("-M"))


def test_linux_check_pseudo_on_a_host_that_lists_no_block_device_judges_the_mounts(monkeypatch, capsys, tmp_path):
    # -P adds the mounts to the table (sda1's mount stays a row with no sysfs listing): rows were judged, so this is
    # not "nothing was checked", and a full one is a problem.
    run = _linux(monkeypatch, tmp_path, "/dev/none")
    _sysfs_block(monkeypatch, [])
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-P"], run) == (0, [], "", "")
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-P"], run, usage=(1000, 950, 50)) == (
        1, ["sda1"], "T\n", "")


def test_linux_check_mounted_only_with_nothing_mounted_could_not_tell(monkeypatch, capsys, tmp_path):
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")
    (tmp_path / "mountinfo").write_text("")  # nothing mounted: -M drops every device
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-M"], run) == (3, [], "", _no_row("-M"))
    # the control: with sdb1 mounted, -M keeps its rows and sdb's failing SMART is judged
    (tmp_path / "mountinfo").write_text(SDB1_MOUNTED)
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-M"], run) == (1, ["sdb1"], "T\n", "")


def test_linux_check_active_only_with_every_device_idle_could_not_tell(monkeypatch, capsys, tmp_path):
    # Every device reads as idle (0 B/s), so -A drops every row: sdb fails its SMART and is not judged.
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-A"], run) == (3, [], "", _no_row("-A"))
    # the control: with throughput on every device, -A keeps the rows
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda p: iter(lambda: (512, 0), None))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-A"], run) == (1, ["sdb", "sdb1"], "T\n", "")


@pytest.mark.parametrize("flag", ["-j", "-J"])
def test_check_that_can_judge_nothing_prints_what_a_healthy_one_does(monkeypatch, capsys, tmp_path, flag):
    # JSON as for a healthy run (the header row, or []); the exit and stderr tell them apart.
    run = _linux(monkeypatch, tmp_path, "/dev/sdb")
    code, names, out, err = _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-v", flag], run)
    assert (code, names, err) == (3, [], _no_row("-v"))
    assert json.loads(out) == ([statblk.ALL_OUTPUT_FIELDS] if flag == "-j" else [])


def test_check_that_can_judge_nothing_names_a_command_that_did_not_answer(monkeypatch, capsys, tmp_path):
    # A run that exits 3 names every command that did not answer, as it does for an unknown row.
    run = _linux(monkeypatch, tmp_path, "/dev/sdb", lsblk=([], NOT_FOUND))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-x", "FSUSE%,SMART"], run) == (
        3, [], "", NOTHING_X + _cut_line("lsblk", 0.5, NOT_FOUND))


def test_mac_check_with_no_pattern_to_invert_could_not_tell(monkeypatch, capsys):
    run = _mac(monkeypatch, "/dev/disk0")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-v"], run) == (3, [], "", _no_row("-v"))


@pytest.mark.parametrize("pattern, names", [("^disk0$", ["disk0"]), ("^/dev/disk0$", ["disk0"]), ("^disk0", DISK0)],
                         ids=["name", "path", "disk and slices"])
def test_mac_check_devname_pattern_matches_the_name_shown(monkeypatch, capsys, pattern, names):
    # macOS names are /dev/diskN, shown as diskN: 1.65 matched only the path, so `-D '^disk0$'` left no row (exit 3).
    run = _mac(monkeypatch, "/dev/disk0")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-D", pattern], run) == (1, names, "T\n", "")


def test_mac_check_with_a_pattern_that_matches_nothing_could_not_tell(monkeypatch, capsys):
    run = _mac(monkeypatch, "/dev/disk0")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "sda"], run) == (3, [], "", _no_row("a pattern"))


SDA1_MOUNTED = "102 99 8:1 / /mnt/data rw,relatime - ext4 /dev/sda1 rw\n"


def _no_dev_nodes(monkeypatch, tmp_path, mountinfo="", nodes=(), failing=None):
    """_virtual's host seen from a container: sysfs lists every device (a `device` link on the whole disks sda and sdb
    only, as on a real host), /dev has a node only for `nodes` (none by default). A disk's smartctl answers OK, or
    FAILED for `failing` (a device path)."""
    run = _virtual(monkeypatch, tmp_path, failing or "/dev/none", disks=True, mountinfo=mountinfo,
                   smart=None if failing else "SMART Health Status: OK")
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p in nodes)
    monkeypatch.setattr(statblk, "has_sysfs_device", lambda disk: os.path.basename(disk) in ("sda", "sdb"))
    return run


@pytest.mark.parametrize("argv", [[], ["-P"]], ids=["plain", "-P"])
def test_linux_check_of_disks_with_no_dev_node_could_not_tell(monkeypatch, capsys, tmp_path, argv):
    # 1.66 left their SMART blank, which counts as healthy: exit 0 with a mount's FSUSE% beside them, though no disk's
    # SMART was read
    run = _no_dev_nodes(monkeypatch, tmp_path, mountinfo=SDA1_MOUNTED)
    code, names, out, err = _run(monkeypatch, capsys, ["--check", "-t", "0.5"] + argv, run)
    assert (code, names) == (3, ["sda", "sda1", "sdb", "sdb1"])


def test_linux_check_of_disks_with_no_dev_node_space_only(monkeypatch, capsys, tmp_path):
    # -x SMART, the space-only check, judges the mount as before; virtual devices stay blank
    run = _no_dev_nodes(monkeypatch, tmp_path, mountinfo=SDA1_MOUNTED)
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5", "-x", "SMART"], run) == (0, [], "", "")
    rows = statblk.get_drives_info(output="NAME,SMART")
    assert dict((r[0], r[1]) for r in rows[1:]) == {**{name: "" for name in VIRTUAL_NAMES},
                                                      "sda": "UNKNOWN", "sda1": "UNKNOWN", "sdb": "UNKNOWN", "sdb1": "UNKNOWN"}


# A partition has no SMART of its own: it reads its disk's. A container given a disk's node (`docker run --device
# /dev/sda`) but not its partitions' reads the disk's SMART for them too (the 1.67 build said UNKNOWN, exit 3).
DISK_NODES = ("/dev/sda", "/dev/sdb")


@pytest.mark.parametrize("argv", [[], ["-P"]], ids=["plain", "-P"])
def test_linux_check_of_disks_given_their_nodes_but_not_their_partitions_judges_them(monkeypatch, capsys, tmp_path, argv):
    run = _no_dev_nodes(monkeypatch, tmp_path, mountinfo=SDA1_MOUNTED, nodes=DISK_NODES)
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"] + argv, run) == (0, [], "", "")
    rows = statblk.get_drives_info(output="NAME,SMART")
    assert dict((r[0], r[1]) for r in rows[1:]) == {**{name: "" for name in VIRTUAL_NAMES},
                                                      "sda": "OK", "sda1": "OK", "sdb": "OK", "sdb1": "OK"}


def test_linux_check_of_a_failing_disk_given_its_node_lists_its_partitions_too(monkeypatch, capsys, tmp_path):
    run = _no_dev_nodes(monkeypatch, tmp_path, nodes=DISK_NODES, failing="/dev/sdb")
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"], run) == (1, ["sdb", "sdb1"], "T\n", "")


def test_linux_check_of_one_disk_given_its_node_and_the_other_not(monkeypatch, capsys, tmp_path):
    # sda's node is here, sdb's is not: sda and sda1 are read, sdb and sdb1 could not be (UNKNOWN, exit 3)
    run = _no_dev_nodes(monkeypatch, tmp_path, nodes=("/dev/sda",))
    assert _run(monkeypatch, capsys, ["--check", "-t", "0.5"], run) == (3, ["sdb", "sdb1"], "T\n", "")
    rows = statblk.get_drives_info(output="NAME,SMART")
    assert dict((r[0], r[1]) for r in rows[1:]) == {**{name: "" for name in VIRTUAL_NAMES},
                                                      "sda": "OK", "sda1": "OK", "sdb": "UNKNOWN", "sdb1": "UNKNOWN"}
