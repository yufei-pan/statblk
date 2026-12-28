import ctypes
import os
import struct
import time
from collections import defaultdict

import pytest

import statblk
from fakes import DARWIN_MOUNT_SAMPLE, MACOS26_DEV, MACOS26_DISKUTIL, MACOS26_MOUNT, FakeCmdResult

REAL_USE_SIZE = statblk.get_statvfs_use_size  # _darwin_machine replaces it


def test_parse_darwin_mount_line():
    dev, ent = statblk.parse_darwin_mount_line(DARWIN_MOUNT_SAMPLE[0])
    assert ent.MOUNTPOINT == "/"
    assert ent.FSTYPE == "apfs"


MOUNT = "/sbin/mount"  # where macOS keeps it


def _darwin_commands(monkeypatch):
    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    monkeypatch.setattr(statblk, "DISKUTIL_PATH", "/usr/sbin/diskutil")
    monkeypatch.setattr(statblk, "MOUNT_PATH", MOUNT)


@pytest.mark.parametrize("line, source, mountpoint, fstype", [
    ("//me@nas/My Share on /Volumes/My Share (smbfs, nodev, nosuid, mounted by me)", "//me@nas/My Share",
     "/Volumes/My Share", "smbfs"),
    ("/dev/disk4s1 on /Volumes/Backup (old) (msdos, local, nodev, nosuid, noowners)", "/dev/disk4s1",
     "/Volumes/Backup (old)", "msdos"),
    ("map auto_home on /System/Volumes/Data/home (autofs, automounted, nobrowse)", "map auto_home",
     "/System/Volumes/Data/home", "autofs"),
    ("/dev/disk5s1 on /Volumes/Work on Mac (apfs, local)", "/dev/disk5s1", "/Volumes/Work on Mac", "apfs"),
    ("//me@nas/Music on NAS on /Volumes/Music (smbfs, nodev, nosuid)", "//me@nas/Music on NAS", "/Volumes/Music", "smbfs"),
], ids=["space in the source", "parenthesis in the mount point", "autofs map", "on in the mount point",
        "on in the source"])
def test_parse_darwin_mount_line_with_spaces(line, source, mountpoint, fstype):
    # 1.63 read the source as one word and the mount point up to the first " (": the share never became a row, and
    # the volume's statvfs ran on "/Volumes/Backup" (FSUSE% ERROR).
    dev, ent = statblk.parse_darwin_mount_line(line)
    assert (dev, ent.MOUNTPOINT, ent.FSTYPE) == (source, mountpoint, fstype)


def test_darwin_a_read_only_mount_says_so():
    line = "/dev/disk6 on /Volumes/IMAGE (udf, local, nodev, nosuid, read-only, noowners)"
    assert statblk.parse_darwin_mount_line(line)[1].READ_ONLY is True
    assert statblk.parse_darwin_mount_line(line.replace("read-only, ", ""))[1].READ_ONLY is False


def test_darwin_mounts_with_spaces_are_rows_and_their_use_is_read(monkeypatch):
    mount = MACOS26_MOUNT + ["//me@nas/My Share on /Volumes/My Share (smbfs, nodev, nosuid, mounted by me)",
                             "/dev/disk4s1 on /Volumes/Backup (old) (msdos, local, nodev, nosuid, noowners)"]
    _darwin_machine(monkeypatch, dev=MACOS26_DEV + ["/dev/disk4", "/dev/disk4s1"], mount=(mount, 0))
    asked = []
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: asked.append(mp) or (1000, 350, 650))
    rows = statblk.get_drives_info(output="NAME,FSUSE%,MOUNTPOINT", pseudo=True, timeout=2)
    assert ["//me@nas/My Share", "35%", "/Volumes/My Share"] in rows
    assert ["disk4s1", "35%", "/Volumes/Backup (old)"] in rows
    assert "/Volumes/Backup (old)" in asked and "/Volumes/Backup" not in asked


def _diskutil_info(monkeypatch, lines, returncode=0):
    _darwin_commands(monkeypatch)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: FakeCmdResult(lines, returncode))
    return statblk.get_macos_diskutil_info(timeout=1)


def test_get_macos_diskutil_info_reads_every_section(monkeypatch):
    # macOS 26 splits each device into sections with blank lines; 1.62 read only the first (no size, type or UUID).
    info = _diskutil_info(monkeypatch, MACOS26_DISKUTIL)
    assert sorted(info) == sorted(MACOS26_DEV)
    assert all(d["SIZE_BYTES"] for d in info.values())
    assert sum(d["FSTYPE"] == "apfs" for d in info.values()) == 13  # Type (Bundle), the word mount prints
    assert info["/dev/disk0"] == {"SIZE_BYTES": 500277792768, "READ_ONLY": False, "FSTYPE": "", "UUID": "",
                                  "LABEL": "", "MODEL": "APPLE SSD AP0512Z", "SERIAL": "", "DISCARD": "Yes", "IMAGE": False}
    # the snapshot at / says "Media Read-Only: Yes", but its container is written to
    assert [device for device in info if info[device]["READ_ONLY"]] == []
    assert info["/dev/disk3s5"]["LABEL"] == "Volume 8"
    assert info["/dev/disk3s5"]["UUID"] == "00000000-0000-4000-8000-000000000014"


@pytest.mark.parametrize("size_line, expected", [
    ("   Disk Size:                 0 B (0 Bytes) (exactly 0 512-Byte-Units)", 0),
    ("   Disk Size:                 Not applicable (no media)", 0),  # an empty slot, as 1.62 read it
    ("   Disk Size:                 Not applicable (no file system)", None),  # no other "Not applicable" is a size
    (None, None),  # diskutil was stopped before the line, or never prints it
], ids=["zero bytes", "no media", "other not applicable", "no line"])
def test_diskutil_size_none_when_it_gave_none(monkeypatch, size_line, expected):
    lines = ["   Device Identifier:         disk5", "   Device Node:               /dev/disk5", "",
             "   Solid State:               No"] + ([size_line] if size_line else [])
    assert _diskutil_info(monkeypatch, lines)["/dev/disk5"]["SIZE_BYTES"] == expected


VOLUME_TOTAL = "   Volume Total Space:        2.0 GB (2000000000 Bytes) (exactly 3906250 512-Byte-Units)"


@pytest.mark.parametrize("disk_size, expected", [
    (None, 2000000000),  # no Disk Size: Volume Total Space is the size (1.38's fallback, for an older macOS)
    ("   Disk Size:                 0 B (0 Bytes) (exactly 0 512-Byte-Units)", 0),  # a Disk Size of 0 is a size given
    ("   Disk Size:                 1.0 GB (1000000000 Bytes) (exactly 1953125 512-Byte-Units)", 1000000000),
], ids=["only Volume Total Space", "Disk Size 0", "Disk Size"])
def test_diskutil_volume_total_space_only_without_a_disk_size(monkeypatch, disk_size, expected):
    lines = ["   Device Node:               /dev/disk5"] + ([disk_size] if disk_size else []) + [VOLUME_TOTAL]
    assert _diskutil_info(monkeypatch, lines)["/dev/disk5"]["SIZE_BYTES"] == expected


@pytest.mark.parametrize("bundle, personality, expected", [
    ("   Type (Bundle):             msdos", "   File System Personality:   MS-DOS FAT32", "msdos"),
    (None, "   File System Personality:   ExFAT", "ExFAT"),  # no Type (Bundle): the personality, as 1.63 read it
], ids=["both", "personality only"])
def test_diskutil_fstype_is_the_word_mount_prints_or_the_personality_when_there_is_no_type(monkeypatch, bundle, personality, expected):
    lines = ["   Device Node:               /dev/disk5", personality] + ([bundle] if bundle else [])
    assert _diskutil_info(monkeypatch, lines)["/dev/disk5"]["FSTYPE"] == expected


def test_a_pattern_matches_mounted_and_unmounted_volumes_alike(monkeypatch):
    # 1.63 read APFS for the unmounted disk3s3 (File System Personality) and apfs for the mounted disk3s5 (mount), so
    # `statblk apfs` missed every unmounted volume.
    _darwin_machine(monkeypatch)
    rows = statblk.get_drives_info(output="NAME,FSTYPE,MOUNTPOINT", filter_patterns=["^apfs$"], timeout=2)
    assert {r[1] for r in rows[1:]} == {"apfs"}
    assert len(rows) - 1 == 13 and ["disk3s3", "apfs", ""] in rows and ["disk3s5", "apfs", "/System/Volumes/Data"] in rows


def test_diskutil_stopped_mid_device_keeps_what_it_read(monkeypatch):
    lines = MACOS26_DISKUTIL[:MACOS26_DISKUTIL.index("   Device Node:               /dev/disk0s1") + 3]
    info = _diskutil_info(monkeypatch, lines, returncode=124)
    assert sorted(info) == ["/dev/disk0", "/dev/disk0s1"]
    assert info["/dev/disk0"]["SIZE_BYTES"] == 500277792768 and info["/dev/disk0s1"]["SIZE_BYTES"] is None


def _darwin_machine(monkeypatch, dev=MACOS26_DEV, mount=(MACOS26_MOUNT, 0), diskutil=(MACOS26_DISKUTIL, 0)):
    """get_drives_info on the test Mac's own output: its /dev nodes, and mount and diskutil as (lines, return code);
    statvfs and smartctl faked."""
    _darwin_commands(monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", None)
    _fake_dev_listing(monkeypatch, [d[len("/dev/"):] for d in dev])
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p in dev)
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: (1000, 350, 650))
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    monkeypatch.setattr(statblk.multiCMD, "run_command",
                        lambda command, **k: FakeCmdResult(*(mount if command == MOUNT else diskutil)))


def _names(rows):
    return [r[0] for r in rows[1:]]


ALL_NAMES = [d[len("/dev/"):] for d in MACOS26_DEV]
UNMOUNTED = ["disk0", "disk0s1", "disk0s2", "disk0s3", "disk1", "disk1s4", "disk2", "disk2s1", "disk2s2", "disk3",
             "disk3s1", "disk3s3"]
# diskutil's lines up to disk1's Device Node: disk0 and its partitions only
BEFORE_DISK1 = MACOS26_DISKUTIL[:MACOS26_DISKUTIL.index("   Device Node:               /dev/disk1")]


def test_unmounted_whole_disk_gets_its_size(monkeypatch):
    _darwin_machine(monkeypatch)
    rows = statblk.get_drives_info(output="NAME,SIZE,MOUNTPOINT", timeout=2)
    assert [r[0] for r in rows[1:]] == [d[len("/dev/"):] for d in MACOS26_DEV]  # every device is listed
    assert ["disk0", "500277792768B", ""] in rows
    assert ["disk3s1s1", "1000B", "/"] in rows


def test_throughput_not_read_on_darwin(monkeypatch):
    # macOS has no per-device throughput to read: READ and WRITE are blank, not a 0 B/s statblk never measured.
    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    it = statblk.get_read_write_rate_throughput_iter("/dev/disk0")
    assert next(it) == (None, None)


def test_darwin_read_and_write_are_blank_and_null(monkeypatch):
    _darwin_machine(monkeypatch)
    rows = statblk.get_drives_info(output="NAME,READ,WRITE", timeout=2, print_bytes=True)
    assert _names(rows) == ALL_NAMES and {(r[1], r[2]) for r in rows[1:]} == {("", "")}
    assert {(o["READ"], o["WRITE"]) for o in statblk.rows_to_objects(rows)} == {(None, None)}


def _fake_dev_listing(monkeypatch, entries):
    real_listdir = os.listdir
    monkeypatch.setattr(
        statblk.os, "listdir", lambda p: list(entries) if p == "/dev" else real_listdir(p)
    )


def test_get_blocks_includes_apfs_snapshot_nodes(monkeypatch):
    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    _fake_dev_listing(monkeypatch, ["disk0", "disk0s1", "disk3s1s1", "disk3s1", "diskX", "null"])
    assert statblk.get_blocks() == ["/dev/disk0", "/dev/disk0s1", "/dev/disk3s1", "/dev/disk3s1s1"]


def test_partition_parent_of_apfs_snapshot(monkeypatch):
    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p == "/dev/disk3")
    assert statblk.get_partition_parent_name("disk3s1s1") == "/dev/disk3"


def test_darwin_sealed_root_listed_without_pseudo(monkeypatch):
    # macOS 11+: `/dev/disk3s1s1 on / (apfs, sealed, local, read-only, journaled)`
    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    _fake_dev_listing(monkeypatch, ["disk3", "disk3s1", "disk3s1s1"])
    mounts = defaultdict(list, {"/dev/disk3s1s1": [statblk.MountEntry("/", "apfs", None)]})
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: mounts)
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: (1000, 350, 650))
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(output="NAME,MOUNTPOINT", timeout=2)
    # No diskutil column, so no size was read for the unmounted disk3 and disk3s1: they stay, as rows with no SIZE.
    assert rows[1:] == [["disk3", ""], ["disk3s1", ""], ["disk3s1s1", "/"]]


@pytest.mark.parametrize("output", ["NAME,SIZE", "NAME,MOUNTPOINT"])
def test_darwin_formated_only_without_fstype_column(monkeypatch, output):
    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    _fake_dev_listing(monkeypatch, ["disk4s1", "disk4s2"])
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: defaultdict(list))
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    info = {
        "/dev/disk4s1": {"SIZE_BYTES": 1000, "FSTYPE": "ExFAT"},
        "/dev/disk4s2": {"SIZE_BYTES": 2000, "FSTYPE": ""},
    }
    monkeypatch.setattr(statblk, "get_macos_diskutil_info", lambda timeout=0, unanswered=None: info)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(output=output, formated_only=True, timeout=2)
    assert [r[0] for r in rows[1:]] == ["disk4s1"]


@pytest.mark.parametrize("timeout, expected", [
    (0, 0),      # -t 0: no limit, as for lsblk, smartctl and statvfs
    (None, 0),   # the library default means no limit too
    (3, 3),      # a non-zero -t bounds diskutil and mount as it bounds the rest
    (0.5, 0.5),
])
def test_darwin_diskutil_and_mount_get_the_timeout(monkeypatch, timeout, expected):
    _darwin_commands(monkeypatch)
    _fake_dev_listing(monkeypatch, ["disk3", "disk3s1"])
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: (1000, 350, 650))
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    calls = {}

    def fake_run_command(command, timeout=0, **kwargs):
        calls[command.split()[0].rsplit("/", 1)[-1]] = timeout
        if command == MOUNT:
            return FakeCmdResult(DARWIN_MOUNT_SAMPLE)
        return FakeCmdResult(MACOS26_DISKUTIL)

    monkeypatch.setattr(statblk.multiCMD, "run_command", fake_run_command)
    statblk.get_drives_info(output="NAME,SIZE,MOUNTPOINT", timeout=timeout)
    assert calls == {"diskutil": expected, "mount": expected}


@pytest.mark.parametrize("returncode", [124, 0, 1, 127], ids=["stopped", "answered", "failed", "not found"])
def test_diskutil_and_mount_that_did_not_answer_are_recorded(monkeypatch, returncode):
    # 124 is multiCMD's return code for a command it stopped at the timeout, 127 for one it did not find; what a
    # command printed before is still read.
    _darwin_commands(monkeypatch)

    def fake_run_command(command, timeout=0, **kwargs):
        if command == MOUNT:
            return FakeCmdResult(DARWIN_MOUNT_SAMPLE, returncode)
        return FakeCmdResult(MACOS26_DISKUTIL, returncode)

    monkeypatch.setattr(statblk.multiCMD, "run_command", fake_run_command)
    unanswered = {}
    assert "/dev/disk3s1" in statblk.get_macos_diskutil_info(timeout=1, unanswered=unanswered)
    assert list(statblk.parseMount(1, unanswered=unanswered)) == ["/dev/disk3s1"]
    assert unanswered == ({} if returncode == 0 else {"diskutil": returncode, "mount": returncode})


@pytest.mark.parametrize("returncode, expected", [(124, ["mount", "diskutil"]), (0, []), (1, [])])
def test_get_drives_info_records_diskutil_and_mount(monkeypatch, returncode, expected):
    # The whole path: what main() prints and decides from comes through get_drives_info's own record; its `cut` list
    # (1.62) still gets what the timeout stopped, in the order they ran: mount first, as -M needs its answer before any
    # smartctl starts (1.72; diskutil ran first before).
    _darwin_commands(monkeypatch)
    _fake_dev_listing(monkeypatch, ["disk3", "disk3s1"])
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: (1000, 350, 650))
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))

    def fake_run_command(command, timeout=0, **kwargs):
        if command == MOUNT:
            return FakeCmdResult(DARWIN_MOUNT_SAMPLE, returncode)
        return FakeCmdResult(MACOS26_DISKUTIL, returncode)

    monkeypatch.setattr(statblk.multiCMD, "run_command", fake_run_command)
    cut, unanswered = [], {}
    rows = statblk.get_drives_info(output="NAME,SIZE,MOUNTPOINT", timeout=2, cut=cut, unanswered=unanswered)
    assert cut == expected
    assert unanswered == ({} if returncode == 0 else {"diskutil": returncode, "mount": returncode})
    assert [r[0] for r in rows[1:]] == ["disk3", "disk3s1"]  # disk3, unmounted, has its diskutil size


def test_mount_and_diskutil_run_before_the_smartctl_starts(monkeypatch):
    # -M needs to know what is mounted before any smartctl starts (a disk none of whose rows is shown gets none), so
    # macOS's mount runs first. diskutil is done too by then: beside it, up to 1.75, a smartctl could not open its disk now
    # and then. With -M only the disks with a mounted volume get a smartctl: disk0 and disk2 have none.
    _darwin_machine(monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    commands = []

    def run_command(command, **k):
        commands.append(command)
        if "smartctl" in command:
            return FakeCmdResult(["SMART Health Status: OK"])
        return FakeCmdResult(*((MACOS26_MOUNT, 0) if command == MOUNT else (MACOS26_DISKUTIL, 0)))
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    rows = statblk.get_drives_info(output="NAME,SIZE,SMART", mounted_only=True, timeout=2)
    assert [command.split()[0].rsplit("/", 1)[1] for command in commands] == ["mount", "diskutil", "smartctl", "smartctl"]
    assert sorted(command.rsplit(" ", 1)[1] for command in commands if "smartctl" in command) == ["/dev/disk1", "/dev/disk3"]
    assert {row[2] for row in rows[1:]} == {"OK"}


def test_a_silent_diskutil_and_mount_are_stopped_and_recorded(monkeypatch, tmp_path):
    # Through the real multiCMD: each prints its first line, then nothing, as a diskutil or mount stuck on a
    # device does. Their first lines are still read.
    def silent(name, first_line):
        path = tmp_path / name
        path.write_text("#!/bin/sh\necho '%s'\nexec sleep 30\n" % first_line)
        path.chmod(0o755)
        return str(path)

    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    monkeypatch.setattr(statblk, "DISKUTIL_PATH", silent("diskutil", "Device Node: /dev/disk3s1"))
    monkeypatch.setattr(statblk, "MOUNT_PATH", silent("mount", DARWIN_MOUNT_SAMPLE[0]))
    unanswered = {}
    start = time.monotonic()
    # The fakes must print their first line within the timeout. On the test Mac, 800 fresh scripts run through
    # multiCMD printed it in 0.110 to 0.227 s (median 0.128 s; 2026-11-20, beside another suite), on Linux in about
    # 0.02 s (30 runs, load 13 to 40 on 32 cores, 2026-11-15). 1.5 s is 6.6 times the slowest; 1.63's 0.3 s was 1.3
    # times, and failed one Mac run in 20.
    info = statblk.get_macos_diskutil_info(timeout=1.5, unanswered=unanswered)
    mounts = statblk.parseMount(1.5, unanswered=unanswered)
    assert time.monotonic() - start < 10
    assert unanswered == {"diskutil": 124, "mount": 124}
    assert "/dev/disk3s1" in info and "/dev/disk3s1" in mounts


def test_a_missing_diskutil_and_mount_are_recorded_as_not_found(monkeypatch, tmp_path):
    # Through the real multiCMD: a command it cannot find answers 127 (cron's PATH on macOS, /usr/bin:/bin, has
    # neither /usr/sbin/diskutil nor /sbin/mount; statblk looks in the sbin directories too, see find_command).
    monkeypatch.setattr(statblk, "IS_DARWIN", True)
    monkeypatch.setattr(statblk, "DISKUTIL_PATH", str(tmp_path / "diskutil"))
    monkeypatch.setattr(statblk, "MOUNT_PATH", str(tmp_path / "mount"))
    unanswered = {}
    assert statblk.get_macos_diskutil_info(timeout=2, unanswered=unanswered) == {}
    assert statblk.parseMount(2, unanswered=unanswered) == {}
    assert unanswered == {"diskutil": 127, "mount": 127}


# The row rule: a filter drops a row only on a value that was read.

@pytest.mark.parametrize("output, diskutil", [
    ("NAME,MOUNTPOINT", (MACOS26_DISKUTIL, 0)),  # no diskutil column: diskutil does not run
    ("NAME,SIZE,MOUNTPOINT", (BEFORE_DISK1, 124)),  # stopped before disk1
])
def test_darwin_device_with_no_size_read_stays_with_a_blank_size(monkeypatch, output, diskutil):
    _darwin_machine(monkeypatch, diskutil=diskutil)
    rows = statblk.get_drives_info(output=output, timeout=2)
    assert _names(rows) == ALL_NAMES
    if "SIZE" in output:
        assert ["disk0", "500277792768B", ""] in rows and ["disk3", "", ""] in rows


@pytest.mark.parametrize("show_zero, listed", [(False, False), (True, True)])
def test_darwin_size_read_as_zero_drops_the_row(monkeypatch, show_zero, listed):
    zero = [line.replace("(500277792768 Bytes)", "(0 Bytes)") if "(500277792768 Bytes)" in line else line
            for line in MACOS26_DISKUTIL]
    _darwin_machine(monkeypatch, diskutil=(zero, 0))
    rows = statblk.get_drives_info(output="NAME,SIZE", show_zero_size_devices=show_zero, timeout=2)
    assert (["disk0", "0B"] in rows) == listed
    assert ("disk0" in _names(rows)) == listed


@pytest.mark.parametrize("mount, diskutil, kept", [
    ((MACOS26_MOUNT, 0), (MACOS26_DISKUTIL, 0), []),  # both answered: the devices diskutil gives no type go
    ((MACOS26_MOUNT, 0), (BEFORE_DISK1, 124), UNMOUNTED),  # diskutil stopped
    ((MACOS26_MOUNT, 0), ([], 127), UNMOUNTED),  # no diskutil answer at all
    ((MACOS26_MOUNT[:2], 124), (MACOS26_DISKUTIL, 0), UNMOUNTED),  # mount stopped
    ((MACOS26_MOUNT[:2], 1), (MACOS26_DISKUTIL, 0), UNMOUNTED),  # mount failed
])
def test_darwin_formated_only_drops_only_a_type_read_as_blank(monkeypatch, mount, diskutil, kept):
    _darwin_machine(monkeypatch, mount=mount, diskutil=diskutil)
    rows = statblk.get_drives_info(output="NAME,FSTYPE", formated_only=True, timeout=2)
    typeless = ["disk0", "disk0s1", "disk0s2", "disk0s3", "disk1", "disk2", "disk3"]  # no File System Personality
    assert [name for name in _names(rows) if name in typeless] == [name for name in kept if name in typeless]
    assert "disk3s5" in _names(rows)


@pytest.mark.parametrize("returncode, listed", [(0, False), (1, True), (124, True)])
def test_darwin_formated_only_keeps_a_device_whose_type_line_diskutil_did_not_reach(monkeypatch, returncode, listed):
    # diskutil's output ends right after disk3s1's Device Node, before its File System Personality: a diskutil that
    # exited 0 answered in full, so that blank type is read; one that failed or was stopped did not.
    cut_at = MACOS26_DISKUTIL.index("   Device Node:               /dev/disk3s1") + 1
    _darwin_machine(monkeypatch, diskutil=(MACOS26_DISKUTIL[:cut_at], returncode))
    rows = statblk.get_drives_info(output="NAME,FSTYPE", formated_only=True, timeout=2)
    assert ("disk3s1" in _names(rows)) == listed


@pytest.mark.parametrize("show_zero, listed", [(False, False), (True, True)])
def test_darwin_empty_slot_is_a_zero_size_device(monkeypatch, show_zero, listed):
    # "Disk Size: Not applicable (no media)" reads as 0, as in 1.62: hidden by default, like any zero-size device.
    slot = ["", "   Device Identifier:         disk9", "   Device Node:               /dev/disk9", "",
            "   Disk Size:                 Not applicable (no media)", "   Solid State:               No"]
    _darwin_machine(monkeypatch, dev=MACOS26_DEV + ["/dev/disk9"], diskutil=(MACOS26_DISKUTIL + slot, 0))
    rows = statblk.get_drives_info(output="NAME,SIZE", show_zero_size_devices=show_zero, timeout=2)
    assert (["disk9", "0B"] in rows) == listed


def test_darwin_formated_only_keeps_a_device_diskutil_did_not_describe(monkeypatch):
    _darwin_machine(monkeypatch, dev=MACOS26_DEV + ["/dev/disk4"])
    rows = statblk.get_drives_info(output="NAME,FSTYPE", formated_only=True, timeout=2)
    assert ["disk4", ""] in rows and "disk0" not in _names(rows)


def test_darwin_active_only_drops_nothing(monkeypatch):
    # macOS has no per-device throughput to read: READ and WRITE are blank (not read), which is not "idle".
    _darwin_machine(monkeypatch)
    rows = statblk.get_drives_info(output="NAME,READ", active_only=True, pseudo=True, timeout=2)
    assert _names(rows)[:len(ALL_NAMES)] == ALL_NAMES and "devfs" in _names(rows)


# A real empty APFS volume of 20 TiB, 2^32 blocks of 4096 bytes and more: a sparse image on the test Mac (macOS 26.6.2), whose own
# disk had 299 GB free, so no more fits into it. diskutil's lines of it, which say that nearly all of it is free.
SPARSE = ["   Device Node:               /dev/disk5s1", "   Type (Bundle):             apfs",
          "   Disk Size:                 22.0 TB (21990022799360 Bytes) (exactly 42949263280 512-Byte-Units)",
          "   Container Total Space:     22.0 TB (21990022799360 Bytes) (exactly 42949263280 512-Byte-Units)",
          "   Container Free Space:      22.0 TB (21987870756864 Bytes) (exactly 42945060072 512-Byte-Units)"]
SPARSE_BLOCKS = (5368657910, 72995442)
BIG_BLOCKS = (5859375000, 292968750)  # a disk of 24 TB, 95% full


class _MacLibc:
    """statfs(2) as macOS's libc has it, for what is mounted at /Volumes/big: struct statfs of sys/mount.h."""

    def __init__(self, names, blocks, free, block_size=4096):
        for name in names:
            setattr(self, name, self._statfs)
        self.answer = struct.pack("=IiQQQQQ", block_size, 1048576, blocks, free, free, 2929687500, 2929687400)

    def _statfs(self, path, buffer):
        if path != b"/Volumes/big":
            return -1
        ctypes.memmove(buffer, self.answer, len(self.answer))
        return 0


@pytest.mark.parametrize("names, there, answer, expected", [
    (["statfs"], BIG_BLOCKS, {}, ("24000000000000", "95%", 1)),
    (["statfs", "statfs$INODE64"], BIG_BLOCKS, {}, ("24000000000000", "95%", 1)),  # x86-64: the plain one is an older call
    (["statfs"], SPARSE_BLOCKS, {}, ("21990022799360", "99%", 1)),
    ([], BIG_BLOCKS, {}, ("6407813955584", "82%", None)),  # nothing to ask: statvfs's
    (["statfs"], BIG_BLOCKS, {"block_size": 512}, ("6407813955584", "82%", None)),  # not the struct we take it for
    (["statfs"], BIG_BLOCKS, {"blocks": 5859375001}, ("6407813955584", "82%", None)),
], ids=["arm64", "x86-64", "a sparse image", "no statfs", "another block size", "another count"])
@pytest.mark.parametrize("diskutil", [(SPARSE, 0), ([], 124), ([], 127), ([], 1)], ids=["answers", "stopped", "not found", "failed"])
def test_a_volume_over_2_to_the_32_blocks_is_counted_in_full(monkeypatch, diskutil, names, there, answer, expected):
    # os.statvfs keeps 32 bits of each count: of 5,859,375,000 blocks 1,564,407,704. What diskutil says of the space is not asked.
    size, use, code = expected
    _darwin_machine(monkeypatch, dev=["/dev/disk5", "/dev/disk5s1"],
                    mount=(["/dev/disk5s1 on /Volumes/big (apfs, local, nodev, nosuid, journaled, noowners)"], 0), diskutil=diskutil)
    monkeypatch.setattr(statblk, "get_statvfs_use_size", REAL_USE_SIZE)
    blocks, free = (count % 2 ** 32 for count in there)
    monkeypatch.setattr(statblk.os, "statvfs", lambda path: os.statvfs_result(
        (1048576, 4096, blocks, free, free, 2929687500, 2929687400, 2929687400, 0, 255)))
    libc = _MacLibc(names, **dict(dict(blocks=there[0], free=there[1]), **answer))
    if "statfs$INODE64" in names:
        libc.statfs = lambda path, buffer: pytest.fail("the older call was asked")
    monkeypatch.setattr(ctypes, "CDLL", lambda name: libc)
    for timeout in (2, 0):  # in a thread, and not
        rows = statblk.get_drives_info(output="NAME,SIZE,FSUSE%", timeout=timeout, print_bytes=True)
        assert ["disk5s1", size, use] in rows
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda rows, **k: "T")
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "--check", "-x", "SMART", "-o", "NAME"])
    assert statblk.main() == code


# An installer's compressed .dmg while it is mounted: its volume is made just large enough. diskutil's words for a read-only medium
# are those of the test Mac (macOS 26), where the snapshot at / has them; the second form is an older macOS's.
@pytest.mark.parametrize("line, use, code", [
    ("   Media Read-Only:           Yes", "N/A", 3),  # alone, it leaves nothing to judge
    ("   Read-Only Media:           Yes", "N/A", 3),
    ("   Media Read-Only:           No", "98%", 1),  # an image that is written to can run out of space
], ids=["read-only", "an older macOS", "written to"])
def test_a_disk_image_nobody_can_write_to_has_no_use_to_judge(monkeypatch, line, use, code):
    _darwin_machine(monkeypatch, dev=["/dev/disk6", "/dev/disk6s1"],
                    mount=(["/dev/disk6s1 on /Volumes/Installer (hfs, local, nodev, nosuid, read-only, noowners, quarantine)"], 0),
                    diskutil=(["   Device Node:               /dev/disk6s1",
                               "   Disk Size:                 50.0 MB (50000000 Bytes) (exactly 97656 512-Byte-Units)", line], 0))
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, *a, **k: (50000000, 49000000, 1000000))
    assert ["disk6s1", use] in statblk.get_drives_info(output="NAME,FSUSE%", timeout=2)
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda rows, **k: "T")
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "--check", "-x", "SMART"])
    assert statblk.main() == code


# A mounted .dmg: diskutil's Protocol for it is "Disk Image". It has no SMART, as a loop device on Linux has none. Up to 1.75 it read
# UNKNOWN wherever smartctl was installed, and --check ended 3 for as long as one was mounted
@pytest.mark.parametrize("protocol, smart, code", [("Disk Image", "", None), ("USB", "UNKNOWN", 3)], ids=["a disk image", "a stick"])
def test_a_disk_image_has_no_smart_to_read(monkeypatch, protocol, smart, code):
    diskutil = [line for node in ("/dev/disk6", "/dev/disk6s1")
                for line in ("   Device Node:               " + node, "   Protocol:                  " + protocol)]
    _darwin_machine(monkeypatch, dev=["/dev/disk6", "/dev/disk6s1"],
                    mount=(["/dev/disk6s1 on /Volumes/Tool (hfs, local, nodev, nosuid, noowners)"], 0), diskutil=(diskutil, 0))
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    answer = statblk.multiCMD.run_command
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda command, **k:
                        FakeCmdResult(["Unable to detect device type"], 1) if "smartctl" in command else answer(command, **k))
    assert ["disk6s1", smart] in statblk.get_drives_info(output="NAME,SMART", timeout=2)
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda rows, **k: "T")
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "--check"])
    assert statblk.main() == code


# diskutil tells an image before the first smartctl starts, so an image gets none, and its cell is blank whatever the disk beside it reads
@pytest.mark.parametrize("task, smart", [
    (lambda: FakeCmdResult(["SMART overall-health self-assessment test result: PASSED"]), "OK"),
    (lambda: FakeCmdResult(alive=True, start_time=0), "TIMEOUT"),
    (lambda: None, "TIMEOUT"),
    (None, "NO SMARTCTL"),
], ids=["an answer", "one that hangs", "a stuck one of an earlier refresh", "no smartctl"])
def test_an_image_gets_no_smartctl_and_its_cell_is_blank(monkeypatch, task, smart):
    diskutil = [line for node, protocol in (("/dev/disk6", "Disk Image"), ("/dev/disk7", "USB"))
                for line in ("   Device Node:               " + node, "   Protocol:                  " + protocol)]
    _darwin_machine(monkeypatch, dev=["/dev/disk6", "/dev/disk7"], mount=([], 0), diskutil=(diskutil, 0))
    asked = []
    if task:
        monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
        monkeypatch.setattr(statblk, "start_smartctl_on", lambda disks, timeout: asked.extend(disks) or {disk: task() for disk in asked})
    assert statblk.get_drives_info(output="NAME,SMART", timeout=2)[1:] == [["disk6", ""], ["disk7", smart]]
    assert asked == (["/dev/disk7"] if task else [])


def test_a_disk_that_leaves_while_diskutil_runs_still_gets_its_smartctl(monkeypatch):
    # diskutil takes a second or more: a USB disk that drops off meanwhile must not read a blank SMART, which --check passes
    _darwin_machine(monkeypatch, dev=["/dev/disk7"], mount=([], 0))
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    here = ["/dev/disk7"]
    monkeypatch.setattr(statblk, "is_block_device", lambda path: path in here)

    def run_command(command, **kwargs):
        if command != MOUNT:
            del here[:]  # it left while diskutil ran
        return FakeCmdResult([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk, "start_smartctl_on",
                        lambda disks, timeout: {disk: FakeCmdResult(["Smartctl open device: failed"], 2) for disk in disks})
    assert statblk.get_drives_info(output="NAME,SMART", timeout=2)[1:] == [["disk7", "UNKNOWN"]]
