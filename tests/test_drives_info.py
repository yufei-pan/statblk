import errno
import os
from collections import defaultdict
from types import SimpleNamespace

import pytest

import statblk
from fakes import FakeCmdResult, make_proc_process, make_sysfs_block, redirect_sys_class_block

REAL_READ_DISCARD_SUPPORT = statblk.read_discard_support
REAL_READ_SIZE = statblk.read_size
REAL_READ_MODEL_AND_SERIAL = statblk.read_model_and_serial
REAL_PARSE_MOUNT = statblk.parseMount
REAL_THROUGHPUT_ITER = statblk.get_read_write_rate_throughput_iter
REAL_FIND_STUCK_SMARTCTL = statblk.find_stuck_smartctl
PASSED = ["SMART overall-health self-assessment test result: PASSED"]


def _mount_table(device="/dev/sda1", mp="/data"):
    return defaultdict(list, {device: [statblk.MountEntry(mp, "ext4", None)]})


def _patch_linux_basics(monkeypatch, devices=None, mounts=None):
    devices = devices or ["/dev/sda1"]
    mounts = mounts if mounts is not None else _mount_table()
    monkeypatch.setattr(statblk, "IS_DARWIN", False)
    monkeypatch.setattr(statblk, "get_blocks", lambda: list(devices))
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: mounts)
    monkeypatch.setattr(statblk, "is_block_device", lambda p: True)
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: "/dev/sda")
    monkeypatch.setattr(
        statblk,
        "get_statvfs_use_size",
        lambda mp, timeout=None, **k: (1000, 350, 650),  # total, used, avail → 35% ceil? 3500/1000=35 exact
    )
    # throughput: finite then zeros
    def fake_tpt(_path):
        yield 100, 200
        while True:
            yield 0, 0

    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", fake_tpt)
    # Keep unit tests off the host's real sysfs / smartctl.
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", None)
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than: set())
    monkeypatch.setattr(statblk, "read_model_and_serial", lambda p: ("", ""))
    monkeypatch.setattr(statblk, "read_discard_support", lambda p: "N/A")
    monkeypatch.setattr(statblk, "read_size", lambda p: 1000)


def _patch_multicmd(monkeypatch, result):
    """Every run_command returns ``result``; records the commands it was given."""
    commands = []

    def run_command(cmd, *a, **k):
        commands.append(cmd)
        return result

    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    return commands


def test_output_and_exclude_columns(monkeypatch):
    _patch_linux_basics(monkeypatch)
    fake = FakeCmdResult(
        ['NAME="/dev/sda1" SIZE="1000" FSTYPE="ext4" UUID="u" LABEL="L"'], 0
    )
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(output="NAME,FSUSE%,MOUNTPOINT", exclude="FSUSE%", timeout=2)
    assert rows[0] == ["NAME", "MOUNTPOINT"]


def test_filter_patterns(monkeypatch):
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/nvme0n1"])
    mounts = _mount_table("/dev/sda1", "/")
    mounts["/dev/nvme0n1"] = [statblk.MountEntry("/mnt", "xfs", None)]
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: mounts)
    fake = FakeCmdResult([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(output="NAME,MOUNTPOINT", filter_patterns=["nvme"], timeout=2)
    names = [r[0] for r in rows[1:]]
    assert any("nvme" in n for n in names)
    assert not any(n.endswith("sda1") or n == "sda1" for n in names)


def test_invert_match_row_filter(monkeypatch):
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/nvme0n1"])
    mounts = _mount_table("/dev/sda1", "/")
    mounts["/dev/nvme0n1"] = [statblk.MountEntry("/mnt", "xfs", None)]
    monkeypatch.setattr(statblk, "parseMount", lambda timeout=0, unanswered=None: mounts)
    fake = FakeCmdResult([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(
        output="NAME,MOUNTPOINT",
        filter_patterns=["nvme"],
        invert_match=True,
        timeout=2,
    )
    names = [r[0] for r in rows[1:]]
    assert "sda1" in names
    assert not any("nvme" in n for n in names)


def test_invert_match_devname_only(monkeypatch):
    mounts = defaultdict(
        list,
        {
            "/dev/sda1": [statblk.MountEntry("/mnt/nvme-backup", "ext4", None)],
            "/dev/nvme0n1": [statblk.MountEntry("/", "xfs", None)],
        },
    )
    _patch_linux_basics(
        monkeypatch, devices=["/dev/sda1", "/dev/nvme0n1"], mounts=mounts
    )
    fake = FakeCmdResult([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    # -D + invert: exclude devices whose name matches "nvme"; mountpoint
    # "/mnt/nvme-backup" must not keep sda1 out (devname-only path).
    rows = statblk.get_drives_info(
        output="NAME,MOUNTPOINT",
        filter_patterns=["nvme"],
        invert_match=True,
        match_devname_only=True,
        timeout=2,
    )
    assert [r[0] for r in rows[1:]] == ["sda1"]
    assert rows[1][1] == "/mnt/nvme-backup"


def test_invert_match_no_patterns_header_only(monkeypatch):
    _patch_linux_basics(monkeypatch)
    fake = FakeCmdResult([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(
        output="NAME,MOUNTPOINT", invert_match=True, timeout=2
    )
    assert rows == [["NAME", "MOUNTPOINT"]]


def test_lsblk_join_uses_timeout(monkeypatch):
    _patch_linux_basics(monkeypatch)
    fake = FakeCmdResult(
        ['NAME="/dev/sda1" SIZE="1000" FSTYPE="ext4" UUID="u" LABEL="L"'], 0
    )
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    statblk.get_drives_info(output="NAME,SIZE,UUID,LABEL,FSTYPE", timeout=7)
    assert len(fake.join_timeouts) == 1
    assert 0 < fake.join_timeouts[0] <= 7  # what is left of the refresh's one deadline


def test_lsblk_is_waited_for_with_timeout_zero(monkeypatch):
    # -t 0 is no limit, as on the SMART path: join(0) would return before a slow lsblk answers.
    _patch_linux_basics(monkeypatch)

    class SlowLsblk(FakeCmdResult):
        def join(self, timeout=None):
            super().join(timeout)
            if timeout is None:  # the fake lsblk answers only for a caller that really waits
                self.stdout = ['NAME="/dev/sda" SIZE="1000" SERIAL="SN123"']

    fake = SlowLsblk([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(output="NAME,SERIAL", timeout=0)
    assert fake.join_timeouts == [None]
    assert rows[1:] == [["sda1", "SN123"]]


def test_mounts_reread_between_get_drives_info_calls(tmp_path, monkeypatch):
    _patch_linux_basics(monkeypatch)
    monkeypatch.setattr(statblk, "parseMount", REAL_PARSE_MOUNT)
    mountinfo = tmp_path / "mountinfo"
    monkeypatch.setattr(statblk, "MOUNTINFO_PATH", str(mountinfo))
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    mountinfo.write_text("100 99 8:1 / /old rw - ext4 /dev/sda1 rw\n")
    r1 = statblk.get_drives_info(output="NAME,MOUNTPOINT", timeout=2)
    mountinfo.write_text("100 99 8:1 / /new rw - ext4 /dev/sda1 rw\n")
    r2 = statblk.get_drives_info(output="NAME,MOUNTPOINT", timeout=2)
    assert r1[1:] == [["sda1", "/old"]]
    assert r2[1:] == [["sda1", "/new"]]


def test_mounted_only_skips_unmounted(monkeypatch):
    mounts = _mount_table("/dev/sda1", "/")
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sda2"], mounts=mounts)
    fake = FakeCmdResult([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    # Unmounted sda2 needs a non-zero size path when mounted_only=False; with
    # mounted_only=True it is skipped before size lookup.
    monkeypatch.setattr(statblk, "read_size", lambda p: 1000)
    rows = statblk.get_drives_info(
        output="NAME,MOUNTPOINT", mounted_only=True, full=True, timeout=2
    )
    assert [r[0] for r in rows[1:]] == ["/dev/sda1"]


def test_best_only_picks_shortest_mount(monkeypatch):
    mounts = defaultdict(
        list,
        {
            "/dev/sda1": [
                statblk.MountEntry("/data/long/path", "ext4", None),
                statblk.MountEntry("/data", "ext4", None),
            ]
        },
    )
    _patch_linux_basics(monkeypatch, mounts=mounts)
    fake = FakeCmdResult([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows_all = statblk.get_drives_info(output="NAME,MOUNTPOINT", best_only=False, timeout=2)
    assert sorted(r[1] for r in rows_all[1:]) == ["/data", "/data/long/path"]
    rows_best = statblk.get_drives_info(output="NAME,MOUNTPOINT", best_only=True, timeout=2)
    assert len(rows_best) == 2
    assert rows_best[1][1] == "/data"


def test_show_zero_size_devices(monkeypatch):
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1"], mounts=defaultdict(list))
    fake = FakeCmdResult(
        ['NAME="/dev/sda1" SIZE="0" FSTYPE="" UUID="" LABEL=""'], 0
    )
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    hidden = statblk.get_drives_info(
        output="NAME,SIZE", show_zero_size_devices=False, timeout=2
    )
    assert len(hidden) == 1
    shown = statblk.get_drives_info(
        output="NAME,SIZE", show_zero_size_devices=True, timeout=2
    )
    assert len(shown) == 2
    assert shown[1][0] == "sda1"
    assert shown[1][1] == "0B"


def test_match_devname_only(monkeypatch):
    mounts = defaultdict(
        list,
        {
            "/dev/sda1": [statblk.MountEntry("/mnt/nvme-backup", "ext4", None)],
            "/dev/nvme0n1": [statblk.MountEntry("/", "xfs", None)],
        },
    )
    _patch_linux_basics(
        monkeypatch, devices=["/dev/sda1", "/dev/nvme0n1"], mounts=mounts
    )
    fake = FakeCmdResult([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    # Full-row filter: mountpoint /mnt/nvme-backup matches "nvme" too.
    rows_any = statblk.get_drives_info(
        output="NAME,MOUNTPOINT", filter_patterns=["nvme"], timeout=2
    )
    names_any = [r[0] for r in rows_any[1:]]
    assert "sda1" in names_any and "nvme0n1" in names_any
    # Device-name-only: only /dev/nvme0n1 matches.
    rows_dev = statblk.get_drives_info(
        output="NAME,MOUNTPOINT",
        filter_patterns=["nvme"],
        match_devname_only=True,
        timeout=2,
    )
    assert [r[0] for r in rows_dev[1:]] == ["nvme0n1"]


def test_formated_only(monkeypatch):
    _patch_linux_basics(
        monkeypatch, devices=["/dev/sda1", "/dev/sda2"], mounts=defaultdict(list)
    )
    fake = FakeCmdResult(
        [
            'NAME="/dev/sda1" SIZE="1000" FSTYPE="ext4" UUID="u" LABEL="L"',
            'NAME="/dev/sda2" SIZE="2000" FSTYPE="" UUID="" LABEL=""',
        ],
        0,
    )
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(
        output="NAME,FSTYPE,SIZE", formated_only=True, timeout=2
    )
    assert [r[0] for r in rows[1:]] == ["sda1"]
    assert rows[1][1] == "ext4"


def test_pseudo_adds_mount_table_keys(monkeypatch):
    mounts = defaultdict(
        list,
        {
            "/dev/sda1": [statblk.MountEntry("/data", "ext4", None)],
            "tmpfs": [statblk.MountEntry("/tmp", "tmpfs", None)],
        },
    )
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1"], mounts=mounts)
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p.startswith("/dev/"))
    fake = FakeCmdResult([], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", lambda *a, **k: fake)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    without = statblk.get_drives_info(
        output="NAME,MOUNTPOINT", pseudo=False, timeout=2
    )
    assert [r[0] for r in without[1:]] == ["sda1"]
    with_pseudo = statblk.get_drives_info(
        output="NAME,MOUNTPOINT", pseudo=True, timeout=2
    )
    names = [r[0] for r in with_pseudo[1:]]
    assert "sda1" in names and "tmpfs" in names
    assert any(r[1] == "/tmp" for r in with_pseudo[1:])


def test_smart_join_bounded_by_timeout(tmp_path, monkeypatch):
    make_sysfs_block(tmp_path, "sda", size_sectors=1)
    _patch_linux_basics(monkeypatch)
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    smart = FakeCmdResult(
        ["SMART overall-health self-assessment test result: PASSED"], 0
    )
    _patch_multicmd(monkeypatch, smart)
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=9)
    assert len(smart.join_timeouts) == 1
    assert 8 < smart.join_timeouts[0] <= 9
    assert rows[1][0] == "sda1"
    assert rows[1][1] == "OK"

def test_exclude_does_not_shrink_later_default_output(monkeypatch):
    _patch_linux_basics(monkeypatch)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    statblk.get_drives_info(exclude="SMART,READ,WRITE", timeout=2)
    rows = statblk.get_drives_info(timeout=2)
    assert rows[0] == [
        "NAME", "FSTYPE", "SIZE", "FSUSE%", "MOUNTPOINT", "SMART", "LABEL",
        "UUID", "MODEL", "SERIAL", "DISCARD", "READ", "WRITE", "IUSE%",
    ]


def test_model_serial_come_from_lsblk_parent_disk(monkeypatch):
    _patch_linux_basics(monkeypatch, devices=["/dev/sda", "/dev/sda1"], mounts=defaultdict(list))
    # sysfs only exposes the 16-byte SCSI INQUIRY model and the WWN
    monkeypatch.setattr(
        statblk, "read_model_and_serial", lambda p: ("WDC WUH721414AL", "naa.5000cca29bf57c9d")
    )
    commands = _patch_multicmd(monkeypatch, FakeCmdResult([
        'NAME="/dev/sda" SIZE="1000" FSTYPE="" UUID="" LABEL="" MODEL="WDC WUH721414ALE604" SERIAL="QGKTNKHT"',
        'NAME="/dev/sda1" SIZE="500" FSTYPE="xfs" UUID="" LABEL="" MODEL="" SERIAL=""',
    ]))
    rows = statblk.get_drives_info(output="NAME,MODEL,SERIAL", timeout=2)
    assert rows[1:] == [
        ["sda", "WDC WUH721414ALE604", "QGKTNKHT"],
        ["sda1", "WDC WUH721414ALE604", "QGKTNKHT"],
    ]
    assert any(c.startswith("lsblk ") for c in commands)


def test_model_serial_fall_back_to_sysfs_when_lsblk_fails(monkeypatch):
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1"], mounts=defaultdict(list))
    monkeypatch.setattr(statblk, "read_model_and_serial", lambda p: ("SysfsModel", "SysfsSerial"))
    _patch_multicmd(monkeypatch, FakeCmdResult([], returncode=1))
    rows = statblk.get_drives_info(output="NAME,MODEL,SERIAL", timeout=2)
    assert rows[1:] == [["sda1", "SysfsModel", "SysfsSerial"]]


def test_smartctl_only_runs_on_disks_with_sysfs_device(tmp_path, monkeypatch):
    make_sysfs_block(tmp_path, "sda", size_sectors=1)  # physical: has device/
    make_sysfs_block(tmp_path, "loop0", size_sectors=1, with_device=False)
    make_sysfs_block(tmp_path, "dm-0", size_sectors=1, with_device=False)
    _patch_linux_basics(
        monkeypatch, devices=["/dev/sda1", "/dev/loop0", "/dev/dm-0"], mounts=defaultdict(list)
    )
    monkeypatch.setattr(
        statblk, "get_partition_parent_name", lambda p: {"/dev/sda1": "/dev/sda"}.get(p, p)
    )
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    redirect_sys_class_block(tmp_path, monkeypatch)
    commands = _patch_multicmd(monkeypatch, FakeCmdResult(
        ["SMART overall-health self-assessment test result: PASSED"]
    ))
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert [c for c in commands if "smartctl" in c] == ["/usr/sbin/smartctl -n standby -H /dev/sda"]
    assert rows[1:] == [["dm-0", ""], ["loop0", ""], ["sda1", "OK"]]


def test_sysfs_caches_refresh_between_calls(tmp_path, monkeypatch):
    # Watch mode: a drive swapped into the same bay keeps the same sysfs path.
    block = make_sysfs_block(tmp_path, "sda", size_sectors=1, discard_max_bytes=0)
    _patch_linux_basics(monkeypatch, devices=["/dev/sda"], mounts=defaultdict(list))
    monkeypatch.setattr(statblk, "read_discard_support", REAL_READ_DISCARD_SUPPORT)
    redirect_sys_class_block(tmp_path, monkeypatch)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    first = statblk.get_drives_info(output="NAME,DISCARD", timeout=2)
    (block / "queue" / "discard_max_bytes").write_text("4096")
    second = statblk.get_drives_info(output="NAME,DISCARD", timeout=2)
    assert first[1:] == [["sda", "No"]]
    assert second[1:] == [["sda", "Yes"]]


@pytest.mark.parametrize("start, smart, joins", [(900.0, "TIMEOUT", 2), (1001.5, "TIMEOUT", 2), (None, "UNKNOWN", 1)],
                         ids=["stuck", "started late, ran its timeout", "never started"])
def test_smartctl_running_at_the_deadline_waited_once_and_marked(tmp_path, monkeypatch, clock, start, smart, joins):
    # smartctl in D-state on a dying disk: terminate/kill can't reap it. One that started by the deadline (1002.0 on
    # the fake clock) is waited for until its own timeout, then reads TIMEOUT; one that had not started (1.69: it
    # waited for a free file descriptor) reads UNKNOWN. Each disk's partitions share one wait and one value.
    make_sysfs_block(tmp_path, "sda", size_sectors=1)
    _patch_linux_basics(
        monkeypatch, devices=["/dev/sda1", "/dev/sda2", "/dev/sda3"], mounts=defaultdict(list)
    )
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    running = FakeCmdResult([], None, alive=True, start_time=start, clock=clock)
    _patch_multicmd(monkeypatch, running)
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert rows[1:] == [["sda1", smart], ["sda2", smart], ["sda3", smart]]
    assert len(running.join_timeouts) == joins


def test_lsblk_starts_before_the_smartctl_commands(tmp_path, monkeypatch):
    # Their starts wait for a free file descriptor, in line: lsblk, started after hundreds of them, could miss the
    # deadline and leave FSTYPE, UUID, MODEL and SERIAL blank.
    make_sysfs_block(tmp_path, "sda", size_sectors=1)
    _patch_linux_basics(monkeypatch, devices=["/dev/sda", "/dev/sda1"], mounts=defaultdict(list))
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    commands = _patch_multicmd(monkeypatch, FakeCmdResult(['NAME="/dev/sda" SIZE="1000" MODEL="M" SERIAL="S"']))
    statblk.get_drives_info(output="NAME,SMART,SERIAL", timeout=2)
    assert [command.split()[0] for command in commands] == ["lsblk", "/usr/sbin/smartctl"]


def test_disk_with_stuck_smartctl_gets_no_new_one(tmp_path, monkeypatch):
    make_sysfs_block(tmp_path, "sda", size_sectors=1)
    make_sysfs_block(tmp_path, "sdb", size_sectors=1)
    _patch_linux_basics(
        monkeypatch, devices=["/dev/sda1", "/dev/sdb1"], mounts=defaultdict(list)
    )
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p[:-1])
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    asked = []
    monkeypatch.setattr(statblk, "find_stuck_smartctl", lambda older_than: asked.append(older_than) or {"/dev/sda"})
    smart = FakeCmdResult(["SMART overall-health self-assessment test result: PASSED"])
    commands = _patch_multicmd(monkeypatch, smart)
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert [c for c in commands if "smartctl" in c] == ["/usr/sbin/smartctl -n standby -H /dev/sdb"]
    assert rows[1:] == [["sda1", "TIMEOUT"], ["sdb1", "OK"]]
    assert asked == [2]  # one scan per refresh, for any smartctl older than --timeout
    assert len(smart.join_timeouts) == 1  # only sdb's: sda's TIMEOUT waited for nothing


@pytest.mark.parametrize("timeout", [0, None], ids=["-t 0", "the library default"])
@pytest.mark.parametrize("age, cell, started", [(61, "TIMEOUT", False), (59, "OK", True)],
                         ids=["older than 60 s", "younger than 60 s"])
def test_with_no_timeout_a_smartctl_older_than_60_s_is_stuck(tmp_path, monkeypatch, timeout, age, cell, started):
    # -t 0 has no --timeout to tell a stuck smartctl by: 1.71 and 1.70 started one beside an earlier run's (cron, another
    # statblk, another tool) every time. A smartctl older than 60 s (STUCK_AGE_WITH_NO_TIMEOUT, smartmontools' own limit
    # for one command) counts as stuck: sda reads TIMEOUT at once and gets none. One younger is left alone: sda gets its
    # own, which its row waits for with no limit. The real scan reads a fake /proc, whose ages count on a fake boot clock.
    make_sysfs_block(tmp_path, "sda", size_sectors=1)
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1"], mounts=defaultdict(list))
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    proc = tmp_path / "proc"
    make_proc_process(proc, 41, ["/usr/sbin/smartctl", "-n", "standby", "-H", "/dev/sda"], age=age)
    monkeypatch.setattr(statblk, "_boot_seconds", lambda: 1000)
    asked = []
    monkeypatch.setattr(statblk, "find_stuck_smartctl",
                        lambda older_than: asked.append(older_than) or REAL_FIND_STUCK_SMARTCTL(older_than, proc=str(proc)))
    commands = _patch_multicmd(monkeypatch, FakeCmdResult(PASSED))
    assert statblk.get_drives_info(output="NAME,SMART", timeout=timeout)[1:] == [["sda1", cell]]
    assert asked == [statblk.STUCK_AGE_WITH_NO_TIMEOUT] == [60]
    assert [c for c in commands if "smartctl" in c] == (["/usr/sbin/smartctl -n standby -H /dev/sda"] if started else [])


HIDDEN = [  # how sda's row is left out before its SMART is read, and sdb's is shown
    pytest.param(dict(mounted_only=True), id="-M"),
    pytest.param(dict(filter_patterns=["sdb"], match_devname_only=True), id="a -D pattern"),
    pytest.param(dict(filter_patterns=["sda"], match_devname_only=True, invert_match=True), id="a -D -v pattern"),
]


@pytest.mark.parametrize("timeout", [0, 2], ids=["-t 0", "-t 2"])
@pytest.mark.parametrize("filters", HIDDEN)
def test_a_disk_none_of_whose_rows_is_shown_gets_no_smartctl(tmp_path, monkeypatch, filters, timeout):
    # -M and a -D pattern drop a row before its SMART is read: its disk gets no smartctl, so none runs with no row to wait
    # for it. 1.71 and 1.70 started one on every disk; in watch mode one that hung ran on beside the next refresh's
    # (1.70), or the end of each refresh stopped it and waited up to 2.5 s (1.71). sdb's row is shown and reads its own.
    make_sysfs_block(tmp_path, "sda", size_sectors=1)
    make_sysfs_block(tmp_path, "sdb", size_sectors=1)
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sdb1"], mounts=_mount_table("/dev/sdb1", "/data"))
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p[:-1])
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    commands = _patch_multicmd(monkeypatch, FakeCmdResult(PASSED))
    assert statblk.get_drives_info(output="NAME,SMART", timeout=timeout, **filters)[1:] == [["sdb1", "OK"]]
    assert [c for c in commands if "smartctl" in c] == ["/usr/sbin/smartctl -n standby -H /dev/sdb"]


def test_a_partition_shown_alone_gets_its_disks_smartctl(tmp_path, monkeypatch):
    # -D '^sda2$' shows one partition of sda and not the disk: the row reads its disk's SMART, so sda gets a smartctl
    # (whose disk a row reads is decided once, by statblk.smart_disk, for the start and for the row).
    make_sysfs_block(tmp_path, "sda", size_sectors=1)
    _patch_linux_basics(monkeypatch, devices=["/dev/sda", "/dev/sda1", "/dev/sda2"], mounts=defaultdict(list))
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p.rstrip("0123456789"))
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    commands = _patch_multicmd(monkeypatch, FakeCmdResult(PASSED))
    rows = statblk.get_drives_info(output="NAME,SMART", filter_patterns=["^sda2$"], match_devname_only=True, timeout=2)
    assert rows[1:] == [["sda2", "OK"]]
    assert [c for c in commands if "smartctl" in c] == ["/usr/sbin/smartctl -n standby -H /dev/sda"]


def test_a_plain_pattern_filters_after_smart_is_read_so_each_disk_gets_its_smartctl(tmp_path, monkeypatch):
    # A pattern without -D is matched against every cell of a row, SMART among them (`statblk FAILED`), so it drops
    # rows only once their SMART is read: each disk gets its smartctl, whichever rows the pattern keeps.
    make_sysfs_block(tmp_path, "sda", size_sectors=1)
    make_sysfs_block(tmp_path, "sdb", size_sectors=1)
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sdb1"], mounts=defaultdict(list))
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p[:-1])
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    commands = []

    def run_command(command, *a, **k):
        commands.append(command)
        failing = command.endswith(" /dev/sda")
        return FakeCmdResult(["SMART overall-health self-assessment test result: FAILED!"] if failing else PASSED)
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(output="NAME,SMART", filter_patterns=["FAILED"], timeout=2)
    assert rows[1:] == [["sda1", "FAILED!"]]
    assert sorted(c for c in commands if "smartctl" in c) == ["/usr/sbin/smartctl -n standby -H /dev/sda",
                                                             "/usr/sbin/smartctl -n standby -H /dev/sdb"]


def _smartctl_disks(commands):
    """The disks the smartctl commands of a run were started on."""
    return [c.rsplit(" ", 1)[1] for c in commands if "smartctl" in c]


def _two_whole_disks(tmp_path, monkeypatch, mounts=None, sectors=(1, 1)):
    """Hardware disks sda and sdb on a fake sysfs (the real read_size), smartctl answering PASSED, nothing mounted unless
    mounts says so (device -> entries); returns the list the commands run are appended to."""
    make_sysfs_block(tmp_path, "sda", size_sectors=sectors[0])
    make_sysfs_block(tmp_path, "sdb", size_sectors=sectors[1])
    _patch_linux_basics(monkeypatch, devices=["/dev/sda", "/dev/sdb"],
                        mounts=defaultdict(list) if mounts is None else mounts)
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p)
    monkeypatch.setattr(statblk, "read_size", REAL_READ_SIZE)
    redirect_sys_class_block(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    return _patch_multicmd(monkeypatch, FakeCmdResult(PASSED))


@pytest.mark.parametrize("timeout", [0, 2], ids=["-t 0", "-t 2"])
@pytest.mark.parametrize("filters", [dict(invert_match=True), dict(invert_match=True, match_devname_only=True)],
                         ids=["-v", "-D -v"])
def test_v_with_no_pattern_shows_no_row_and_starts_no_smartctl(tmp_path, monkeypatch, filters, timeout):
    # `-v` alone keeps no row, so no disk is read: a smartctl on each (under --sudo, a sign-in) would be waited for and
    # its row dropped for nothing, every refresh
    commands = _two_whole_disks(tmp_path, monkeypatch)
    assert statblk.get_drives_info(output="NAME,SMART", timeout=timeout, **filters) == [["NAME", "SMART"]]
    assert _smartctl_disks(commands) == []


@pytest.mark.parametrize("timeout", [0, 2], ids=["-t 0", "-t 2"])
def test_a_whole_disk_of_size_0_gets_no_smartctl_unless_it_is_shown(tmp_path, monkeypatch, timeout):
    # an empty card reader or optical drive: sysfs gives its size as 0 before any smartctl starts, so its row (hidden by
    # default) needs none, every refresh; with --show_zero_size_devices the row is shown and reads one
    commands = _two_whole_disks(tmp_path, monkeypatch, sectors=(0, 1))
    assert statblk.get_drives_info(output="NAME,SMART", timeout=timeout)[1:] == [["sdb", "OK"]]
    assert _smartctl_disks(commands) == ["/dev/sdb"]
    commands.clear()
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=timeout, show_zero_size_devices=True)
    assert rows[1:] == [["sda", "OK"], ["sdb", "OK"]]
    assert sorted(_smartctl_disks(commands)) == ["/dev/sda", "/dev/sdb"]


def test_active_only_leaves_an_idle_unmounted_disk_out_before_its_smartctl_starts(tmp_path, monkeypatch):
    # watch mode turns -A on from the second refresh: an idle disk's row is dropped on its throughput, read before the
    # starts, once a refresh (so each sample is the interval's rate, and a hidden disk's counter stays current too)
    commands = _two_whole_disks(tmp_path, monkeypatch)
    rates = {"sda": (0, 0), "sdb": (5, 0)}
    reads = []

    def throughput(path):
        name = os.path.basename(path)
        while True:
            reads.append(name)
            yield rates[name]
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", throughput)
    tpt = {}
    for _ in range(2):
        rows = statblk.get_drives_info(output="NAME,SMART,READ", active_only=True, timeout=2, tptDict=tpt)
        assert rows[1:] == [["sdb", "OK", "5B/s"]]
    assert _smartctl_disks(commands) == ["/dev/sdb", "/dev/sdb"]  # one each refresh, none for sda
    assert reads == ["sda", "sdb"] * 2


@pytest.mark.parametrize("usage, kept", [
    (lambda mp, timeout=None, **k: (1000, 350, 650), []),
    (lambda mp, timeout=None, **k: None, [["sda", "OK", "TIMEOUT"]]),
], ids=["statvfs answers: idle, dropped", "statvfs hangs: stays shown"])
def test_active_only_still_reads_smart_for_an_idle_mounted_disk(tmp_path, monkeypatch, usage, kept):
    # a mount's idle test comes after its statvfs, which can hang, and a mount that failed stays shown under -A: its disk
    # reads SMART first (sdb, not mounted, is idle and left out before the starts)
    commands = _two_whole_disks(tmp_path, monkeypatch, mounts=_mount_table("/dev/sda", "/data"))
    monkeypatch.setattr(statblk, "get_statvfs_use_size", usage)
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda path: iter(lambda: (0, 0), None))
    rows = statblk.get_drives_info(output="NAME,SMART,FSUSE%", active_only=True, timeout=2)
    assert rows[1:] == kept
    assert _smartctl_disks(commands) == ["/dev/sda"]


def test_formated_only_is_applied_after_smart_is_read(tmp_path, monkeypatch):
    # -F needs lsblk's answer, which is not in hand before the starts: waiting for it would hold every smartctl back, and
    # a hung lsblk would make each refresh up to one --timeout longer. So a disk that -F leaves out still gets its
    # smartctl (README).
    commands = _two_whole_disks(tmp_path, monkeypatch)
    lsblk = ['NAME="/dev/sda" SIZE="1000" FSTYPE="" UUID="" LABEL="" MODEL="" SERIAL=""',
             'NAME="/dev/sdb" SIZE="1000" FSTYPE="ext4" UUID="" LABEL="" MODEL="" SERIAL=""']

    def run_command(command, *a, **k):
        commands.append(command)
        return FakeCmdResult(lsblk if command.startswith("lsblk") else PASSED)
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    rows = statblk.get_drives_info(output="NAME,SMART", formated_only=True, timeout=2)
    assert rows[1:] == [["sdb", "OK"]]
    assert sorted(_smartctl_disks(commands)) == ["/dev/sda", "/dev/sdb"]


@pytest.mark.parametrize("call", [
    pytest.param(lambda disks: statblk.start_smartctl(block_devices=disks, timeout=2), id="by keyword"),
    pytest.param(lambda disks: statblk.start_smartctl(disks, 2), id="by position"),
    pytest.param(lambda disks: statblk.start_smartctl(iter(disks), 2), id="an iterator"),
])
def test_start_smartctl_keeps_1_71s_parameters(tmp_path, monkeypatch, call):
    # 1.71's start_smartctl(block_devices, timeout): its first parameter keeps its name and meaning (1.72 as first built
    # renamed it, so a keyword call raised TypeError), and any iterable does, an iterator too (one the membership check
    # used up left every disk after the first without a smartctl)
    commands = _two_whole_disks(tmp_path, monkeypatch)
    started = call(["/dev/sda", "/dev/sdb"])
    assert sorted(started) == ["/dev/sda", "/dev/sdb"] and all(task is not None for task in started.values())
    assert sorted(_smartctl_disks(commands)) == ["/dev/sda", "/dev/sdb"]


def test_a_device_whose_node_goes_as_the_starts_begin_still_has_its_smartctl_joined(tmp_path, monkeypatch):
    # sdb's node goes (a USB disk pulled) as the starts begin: the fake takes it away when sda's smartctl starts, before
    # sdb's own. Its row reads the disk decided before the starts, so the smartctl is waited for and its answer shown.
    # Decided again at the row, no disk was found, nothing joined it, and at -t 0 it would have run on, watched by no row.
    _two_whole_disks(tmp_path, monkeypatch)
    nodes = {"/dev/sda", "/dev/sdb"}
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p in nodes)
    ran = {}

    def run_command(command, *a, **k):
        task = ran[command.rsplit(" ", 1)[1]] = FakeCmdResult(PASSED)
        nodes.discard("/dev/sdb")  # at the first start, sda's: sdb's node is gone before its own start and its row
        return task
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=0)
    assert sorted(ran) == ["/dev/sda", "/dev/sdb"]
    assert rows[1:] == [["sda", "OK"], ["sdb", "OK"]]
    assert [len(task.join_timeouts) for task in ran.values()] == [1, 1]


def test_hung_mount_shown_as_timeout(monkeypatch):
    mounts = _mount_table("/dev/sda1", "/mnt/nfs-gone")
    _patch_linux_basics(monkeypatch, mounts=mounts)
    monkeypatch.setattr(statblk, "get_statvfs_use_size", lambda mp, timeout=None, **k: None)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(output="NAME,SIZE,FSUSE%,MOUNTPOINT", timeout=2)
    assert rows[1:] == [["sda1", "", "TIMEOUT", "/mnt/nfs-gone"]]


@pytest.mark.parametrize("error", [OSError(errno.EIO, "Input/output error"), PermissionError(errno.EACCES, "denied")],
                         ids=["EIO", "PermissionError"])
def test_mount_whose_statvfs_fails_shown_as_error(monkeypatch, error):
    # Not a zero-size filesystem (dropped) and not a hang (TIMEOUT): the row stays, with no size and FSUSE% ERROR.
    mounts = _mount_table("/dev/sda1", "/mnt/dead")
    _patch_linux_basics(monkeypatch, mounts=mounts)

    def failing(mountpoint, timeout=None, **k):
        raise error

    monkeypatch.setattr(statblk, "get_statvfs_use_size", failing)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(output="NAME,SIZE,FSUSE%,MOUNTPOINT", timeout=2)
    assert rows[1:] == [["sda1", "", "ERROR", "/mnt/dead"]]
    rows = statblk.get_drives_info(output="NAME,SIZE,FSUSE%,MOUNTPOINT", timeout=2, print_bytes=True)
    assert statblk.rows_to_objects(rows) == [{"NAME": "sda1", "SIZE": None, "FSUSE%": None, "MOUNTPOINT": "/mnt/dead"}]


def test_autofs_mounts_ignored(tmp_path, monkeypatch):
    # stat-ing an autofs mountpoint triggers the automount (df skips them too)
    mountinfo = tmp_path / "mountinfo"
    mountinfo.write_text(
        "40 30 0:40 / /proc/sys/fs/binfmt_misc rw,relatime - autofs systemd-1 rw,fd=33\n"
        "100 99 8:1 / /data rw - ext4 /dev/sda1 rw\n"
    )
    monkeypatch.setattr(statblk, "MOUNTINFO_PATH", str(mountinfo))
    monkeypatch.setattr(statblk, "IS_DARWIN", False)
    table = REAL_PARSE_MOUNT()
    assert list(table) == ["/dev/sda1"]


def test_unmounted_size_is_lsblks_and_sysfs_is_read_once_a_refresh(monkeypatch):
    # sysfs's size is read once a refresh, for the decision made before the starts (a size of 0 hides the row, and its disk
    # gets no smartctl: test_a_whole_disk_of_size_0_gets_no_smartctl_unless_it_is_shown asserts that; no smartctl starts
    # here); the row shows lsblk's size when lsblk gave one
    _patch_linux_basics(monkeypatch, mounts=defaultdict(list))
    reads = []
    monkeypatch.setattr(statblk, "read_size", lambda p: reads.append(p) or 1)
    _patch_multicmd(monkeypatch, FakeCmdResult(
        ['NAME="/dev/sda1" SIZE="1000" FSTYPE="" UUID="" LABEL="" MODEL="" SERIAL=""']
    ))
    rows = statblk.get_drives_info(output="NAME,SIZE", timeout=2)
    assert rows[1:] == [["sda1", "1000B"]]
    assert reads == ["/sys/class/block/sda1"]


def test_invert_match_no_patterns_devname_only_header_only(monkeypatch):
    _patch_linux_basics(monkeypatch)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(
        output="NAME,MOUNTPOINT", invert_match=True, match_devname_only=True, timeout=2
    )
    assert rows == [["NAME", "MOUNTPOINT"]]


def test_devices_in_natural_order(monkeypatch):
    devices = ["/dev/sda10", "/dev/sda2", "/dev/sda1", "/dev/nvme0n1p10", "/dev/nvme0n1p2", "/dev/sda"]
    _patch_linux_basics(monkeypatch, devices=devices, mounts=defaultdict(list))
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(output="NAME", timeout=2)
    assert [r[0] for r in rows[1:]] == [
        "nvme0n1p2", "nvme0n1p10", "sda", "sda1", "sda2", "sda10",
    ]


def _make_dm_device(tmp_path, kname, dm_name):
    block = make_sysfs_block(tmp_path, kname, size_sectors=1, with_device=False)
    (block / "dm").mkdir()
    (block / "dm" / "name").write_text(dm_name + "\n")
    return block


def test_dm_devices_shown_by_mapper_name(tmp_path, monkeypatch):
    _make_dm_device(tmp_path, "dm-1", "pve-root")
    make_sysfs_block(tmp_path, "sda1", size_sectors=1)
    _patch_linux_basics(monkeypatch, devices=["/dev/dm-1", "/dev/sda1"], mounts=defaultdict(list))
    redirect_sys_class_block(tmp_path, monkeypatch)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    short = statblk.get_drives_info(output="NAME", timeout=2)
    full = statblk.get_drives_info(output="NAME", full=True, timeout=2)
    assert [r[0] for r in short[1:]] == ["pve-root", "sda1"]
    assert [r[0] for r in full[1:]] == ["/dev/mapper/pve-root", "/dev/sda1"]
    assert statblk.get_mapper_path("nas:/vol/dm-1") == "nas:/vol/dm-1"  # a share, not the device


def test_devname_filter_matches_mapper_name(tmp_path, monkeypatch):
    _make_dm_device(tmp_path, "dm-1", "pve-root")
    _make_dm_device(tmp_path, "dm-0", "pve-swap")
    _patch_linux_basics(monkeypatch, devices=["/dev/dm-0", "/dev/dm-1"], mounts=defaultdict(list))
    redirect_sys_class_block(tmp_path, monkeypatch)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(
        output="NAME", filter_patterns=["root"], match_devname_only=True, timeout=2
    )
    assert [r[0] for r in rows[1:]] == ["pve-root"]


# -D matches the device path and the name NAME shows: 1.65 matched only /dev/sda1 and /dev/mapper/pve-root, so an
# anchored name (^sda1$, ^pve-root$) matched nothing. Every pattern that matched in 1.65 still matches.
@pytest.mark.parametrize("pattern, kept", [
    ("^sda1$", ["sda1"]),  # the kernel name, as NAME shows it (1.65: nothing)
    ("^pve-root$", ["pve-root"]),  # the mapper name, as NAME shows it (1.65: nothing)
    ("^dm-1$", ["pve-root"]),  # the kernel name of the device-mapper device (1.65: nothing)
    ("^/dev/sda1$", ["sda1"]),  # the device path, as in 1.65
    ("^/dev/mapper/pve-root$", ["pve-root"]),  # the mapper path, as in 1.65
    ("^/dev/dm-1$", ["pve-root"]),
    ("sda", ["sda1", "sda2"]),  # unanchored, as in 1.65
    ("^sda", ["sda1", "sda2"]),  # 1.65: nothing
    ("^sda1$|^pve", ["pve-root", "sda1"]),
    ("^sda$", []),  # the disk is not listed here: a partition's name is its own
], ids=lambda v: v if isinstance(v, str) else None)
@pytest.mark.parametrize("full", [False, True], ids=["NAME short", "-R"])
def test_devname_filter_matches_the_name_shown_and_the_path(tmp_path, monkeypatch, pattern, kept, full):
    _make_dm_device(tmp_path, "dm-1", "pve-root")
    make_sysfs_block(tmp_path, "sda1", size_sectors=1, is_partition=True)
    make_sysfs_block(tmp_path, "sda2", size_sectors=1, is_partition=True)
    _patch_linux_basics(monkeypatch, devices=["/dev/dm-1", "/dev/sda1", "/dev/sda2"], mounts=defaultdict(list))
    redirect_sys_class_block(tmp_path, monkeypatch)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(output="NAME", filter_patterns=[pattern], match_devname_only=True, full=full,
                                   timeout=2)
    assert [statblk.display_device_name(r[0], False) for r in rows[1:]] == kept
    # -v keeps exactly the rest: a -v pattern that matches a name drops that row (1.65 kept it when only the name
    # matched)
    rows = statblk.get_drives_info(output="NAME", filter_patterns=[pattern], match_devname_only=True,
                                   invert_match=True, full=full, timeout=2)
    assert [statblk.display_device_name(r[0], False) for r in rows[1:]] == [
        n for n in ["pve-root", "sda1", "sda2"] if n not in kept]


def test_devname_filter_on_a_pseudo_mount_matches_its_source(monkeypatch):
    # -P: a network or pseudo filesystem's device is its mount source, shown as it is; no part of it is a name of its
    # own (`-D '^export$'` does not match server:/export).
    mounts = defaultdict(list, {"server:/export": [statblk.MountEntry("/mnt/nfs", "nfs", None)]})
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1"], mounts=mounts)
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p.startswith("/dev/"))
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    for pattern, kept in (("^server:/export$", ["server:/export"]), ("^export$", []), ("^sda1$", ["sda1"])):
        rows = statblk.get_drives_info(output="NAME", filter_patterns=[pattern], match_devname_only=True, pseudo=True,
                                       timeout=2)
        assert [r[0] for r in rows[1:]] == kept, pattern


def test_pseudo_asks_the_system_for_no_mount_source_outside_dev(monkeypatch):
    # -P: a mount source is any text (a share, a word, a path on a dead server). Up to 1.72 each was stat()ed in the main
    # thread, a relative one in the current folder, where a dead share held statblk for ever.
    sources = ["server:/export", "//srv/share", "tmpfs", "/mnt/dead/loop.img"]
    mounts = defaultdict(list, {source: [statblk.MountEntry("/mnt/%d" % n, "nfs", None)] for n, source in enumerate(sources)})
    real_is_block_device = statblk.is_block_device
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1"], mounts=mounts)
    monkeypatch.setattr(statblk, "is_block_device", real_is_block_device)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    asked = []
    real_stat = os.stat
    monkeypatch.setattr(statblk.os, "stat", lambda path, *a, **k: asked.append(path) or real_stat(path, *a, **k))
    rows = statblk.get_drives_info(output="NAME,SMART,MOUNTPOINT", pseudo=True, timeout=2)
    assert set(sources) <= {row[0] for row in rows[1:]}
    assert [path for path in asked if path in sources] == []
    assert "/dev/sda1" in asked  # a name under /dev is still asked whether it is a block device


def _squashfs_mounts():
    return defaultdict(
        list,
        {
            "/dev/loop0": [statblk.MountEntry("/snap/core22/2437", "squashfs", None)],
            "/dev/loop1": [statblk.MountEntry("/mnt/image", "ext4", None)],
            "/dev/sdb1": [statblk.MountEntry("/mnt/live", "squashfs", None)],
        },
    )


def test_squashfs_loop_mounts_hidden_by_default(monkeypatch):
    devices = ["/dev/loop0", "/dev/loop1", "/dev/sdb1"]
    _patch_linux_basics(monkeypatch, devices=devices, mounts=_squashfs_mounts())
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    hidden = statblk.get_drives_info(output="NAME,FSTYPE", timeout=2)
    # Only the snap loop goes: a loop disk image and a non-loop squashfs stay.
    assert hidden[1:] == [["loop1", "ext4"], ["sdb1", "squashfs"]]
    shown = statblk.get_drives_info(output="NAME,FSTYPE", show_squashfs=True, timeout=2)
    assert [r[0] for r in shown[1:]] == ["loop0", "loop1", "sdb1"]


def test_squashfs_loop_hidden_regardless_of_output_columns(monkeypatch):
    # Mounted FSTYPE comes from mountinfo, so hiding works without the FSTYPE column.
    _patch_linux_basics(monkeypatch, devices=["/dev/loop0"], mounts=_squashfs_mounts())
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(output="NAME,MOUNTPOINT", timeout=2)
    assert rows[1:] == []


def test_unmounted_squashfs_loop_hidden_by_lsblk_fstype(monkeypatch):
    _patch_linux_basics(monkeypatch, devices=["/dev/loop0", "/dev/loop1"], mounts=defaultdict(list))
    _patch_multicmd(monkeypatch, FakeCmdResult([
        'NAME="/dev/loop0" SIZE="1000" FSTYPE="squashfs" UUID="" LABEL=""',
        'NAME="/dev/loop1" SIZE="1000" FSTYPE="ext4" UUID="" LABEL=""',
    ], 0))
    rows = statblk.get_drives_info(output="NAME,FSTYPE", timeout=2)
    assert rows[1:] == [["loop1", "ext4"]]
    shown = statblk.get_drives_info(output="NAME,FSTYPE", show_squashfs=True, timeout=2)
    assert [r[0] for r in shown[1:]] == ["loop0", "loop1"]


_FORMATTED_AND_BLANK_LSBLK = [
    'NAME="/dev/sda1" SIZE="1000" FSTYPE="ext4" UUID="u" LABEL="L"',
    'NAME="/dev/sda2" SIZE="2000" FSTYPE="" UUID="" LABEL=""',
]


def test_formated_only_without_fstype_column(monkeypatch):
    # -F needs FSTYPE even when it isn't a displayed column.
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sda2"], mounts=defaultdict(list))
    _patch_multicmd(monkeypatch, FakeCmdResult(_FORMATTED_AND_BLANK_LSBLK, 0))
    rows = statblk.get_drives_info(output="NAME,SIZE", formated_only=True, timeout=2)
    assert rows == [["NAME", "SIZE"], ["sda1", "1000B"]]


def test_formated_only_runs_lsblk_without_lsblk_columns(monkeypatch):
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sda2"], mounts=defaultdict(list))
    commands = _patch_multicmd(monkeypatch, FakeCmdResult(_FORMATTED_AND_BLANK_LSBLK, 0))
    rows = statblk.get_drives_info(output="NAME,MOUNTPOINT", formated_only=True, timeout=2)
    assert any(cmd.startswith("lsblk") for cmd in commands)
    assert rows == [["NAME", "MOUNTPOINT"], ["sda1", ""]]


@pytest.mark.parametrize("result, kept", [
    (FakeCmdResult(_FORMATTED_AND_BLANK_LSBLK, 0), ["sda1"]),  # lsblk answered: sda2 has no filesystem
    (FakeCmdResult([], returncode=124), ["sda1", "sda2"]),  # stopped at --timeout
    (FakeCmdResult([], returncode=None, alive=True), ["sda1", "sda2"]),  # still running at the deadline
    (FakeCmdResult([], returncode=127), ["sda1", "sda2"]),  # no lsblk installed
])
def test_formated_only_drops_only_a_type_read_as_blank(monkeypatch, result, kept):
    # An unmounted device's FSTYPE comes only from lsblk: one that did not answer in full read no type, not "none".
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sda2"], mounts=defaultdict(list))
    _patch_multicmd(monkeypatch, result)
    rows = statblk.get_drives_info(output="NAME,FSTYPE", formated_only=True, timeout=2)
    assert [r[0] for r in rows[1:]] == kept


def test_formated_only_drops_a_device_lsblk_did_not_list(monkeypatch):
    # lsblk exited 0 without sda3: -F takes that answer for every device, as 1.63 did. lsblk leaves out RAM disks,
    # empty devices and a device that just went away, and a rule that kept what it did not list showed those under -F.
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sda2", "/dev/sda3"], mounts=defaultdict(list))
    _patch_multicmd(monkeypatch, FakeCmdResult(_FORMATTED_AND_BLANK_LSBLK, 0))
    rows = statblk.get_drives_info(output="NAME,FSTYPE", formated_only=True, timeout=2)
    assert rows[1:] == [["sda1", "ext4"]]


def test_active_only_keeps_the_pseudo_rows(monkeypatch):
    # -A filters the devices whose throughput it can read; a -P filesystem (tmpfs, nfs) has none, so it stays, as on
    # macOS. 1.63 dropped every -P row on Linux.
    mounts = defaultdict(list, {
        "/dev/sda1": [statblk.MountEntry("/data", "ext4", None)],
        "/dev/sdb1": [statblk.MountEntry("/idle", "ext4", None)],
        "tmpfs": [statblk.MountEntry("/tmp", "tmpfs", None)],
        "server:/export": [statblk.MountEntry("/mnt/nfs", "nfs4", None)],
    })
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sdb1"], mounts=mounts)
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p.startswith("/dev/"))
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter",
                        lambda p: iter(lambda: (0, 0) if p.endswith("sdb1") else (100, 0), None))
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(output="NAME,MOUNTPOINT", pseudo=True, active_only=True, timeout=2)
    assert rows[1:] == [["sda1", "/data"], ["server:/export", "/mnt/nfs"], ["tmpfs", "/tmp"]]


@pytest.mark.parametrize("throughput, kept", [((0, 0), False), ((None, None), True), ((None, 0), True), ((0, 5), True)],
                         ids=["read as idle", "not read", "one direction not read", "active"])
def test_active_only_drops_only_a_device_read_as_idle(monkeypatch, throughput, kept):
    # A stat that could not be read (the device vanished after the listing) is not idle; 1.63 read it as 0 B/s.
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1"])
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda p: iter(lambda: throughput, None))
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(output="NAME,READ,WRITE", active_only=True, timeout=2, print_bytes=True)
    assert rows[1:] == ([["sda1", "" if throughput[0] is None else str(throughput[0]),
                          "" if throughput[1] is None else str(throughput[1])]] if kept else [])


STAT_BEFORE = "0 0 2000 1000 0 0 4000 2000 0 0 0\n"  # 1000 KiB read in 1 s busy, 2000 KiB written in 2 s: both 1024000 B/s
STAT_RESET = "0 0 100 100 0 0 200 200 0 0 0\n"  # below STAT_BEFORE: 50 KiB read in 0.1 s busy, 100 KiB written in 0.2 s


@pytest.mark.parametrize("missing_at_the_next_refresh, expected", [
    (False, ["", ""]),  # listed at the refresh after the reset: the counter went back, no rate for that interval
    (True, ["512000", "512000"]),  # not listed at one refresh: it starts over on its return, with its since-boot average
], ids=["listed", "missing for a refresh"])
def test_a_device_missing_at_a_refresh_starts_its_rate_over_on_return(monkeypatch, tmp_path, missing_at_the_next_refresh,
                                                                       expected):
    # get_drives_info() drops the throughput iterator of a device that get_blocks() leaves out, so one removed and added
    # again while absent from a refresh gets a new one: its since-boot average again (as the first query shows), not
    # the blank that a counter going back gives a device that stays listed (README, READ / WRITE numbers).
    block = make_sysfs_block(tmp_path, "sda1", size_sectors=10)
    stat = block / "stat"
    redirect_sys_class_block(tmp_path, monkeypatch)
    devices = ["/dev/sda1"]
    _patch_linux_basics(monkeypatch, devices=devices, mounts=defaultdict(list))
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", REAL_THROUGHPUT_ITER)
    ticks = iter(range(100, 200, 2))
    monkeypatch.setattr(statblk, "time", SimpleNamespace(monotonic=lambda: next(ticks)))
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    tptDict = {}

    def refresh():
        return statblk.get_drives_info(output="NAME,READ,WRITE", timeout=0, print_bytes=True, tptDict=tptDict)[1:]

    stat.write_text(STAT_BEFORE)
    assert refresh() == [["sda1", "1024000", "1024000"]]  # the first query: since boot
    if missing_at_the_next_refresh:
        devices.clear()
        assert refresh() == []
        devices.append("/dev/sda1")
    stat.write_text(STAT_RESET)
    assert refresh() == [["sda1"] + expected]


def _stat(read_sectors, write_sectors):
    return f"0 0 {read_sectors} 1000 0 0 {write_sectors} 2000 0 0 0\n"


@pytest.mark.parametrize("hide, stat_at_hide, expected", [
    # -D and -M never reach a device they hide, so its counter keeps its last sample: on its return READ and WRITE are
    # the rates over the whole gap, (10000 - 2000) sectors in 4 s and (20000 - 4000) in 4 s
    ({"match_devname_only": True, "filter_patterns": ["zzz"]}, (4000, 8000), ["1024000", "2048000"]),
    ({"mounted_only": True, "unmount": True}, (4000, 8000), ["1024000", "2048000"]),
    # -A samples a device before it drops it for being idle: the rates are over the last 2 s, (10000 - 2000) sectors
    ({"active_only": True}, (2000, 4000), ["2048000", "4096000"]),
    # a pattern (not -D) filters the rows, after the device was sampled
    ({"filter_patterns": ["zzz"]}, (4000, 8000), ["1536000", "3072000"]),
], ids=["-D", "-M", "-A", "pattern"])
def test_a_device_the_table_hides_keeps_its_counter_unless_it_leaves_the_listing(monkeypatch, tmp_path, hide,
                                                                                  stat_at_hide, expected):
    # Only a device get_blocks() stops listing starts over (the test above); one the table hides is sampled or not
    # by what hides it (README, READ / WRITE numbers).
    block = make_sysfs_block(tmp_path, "sda1", size_sectors=10)
    redirect_sys_class_block(tmp_path, monkeypatch)
    mounts = _mount_table("/dev/sda1", "/mnt/a")
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1"], mounts=mounts)
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", REAL_THROUGHPUT_ITER)
    clock = [100]
    monkeypatch.setattr(statblk, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    tptDict = {}
    options = dict(output="NAME,READ,WRITE", timeout=0, print_bytes=True, tptDict=tptDict)
    shown = dict(options, **{k: v for k, v in hide.items() if k in ("match_devname_only", "mounted_only")})
    if "match_devname_only" in hide:
        shown["filter_patterns"] = ["sda"]

    def refresh(now, stat, kwargs):
        clock[0] = now
        (block / "stat").write_text(_stat(*stat))
        return statblk.get_drives_info(**{k: v for k, v in kwargs.items() if k != "unmount"})[1:]

    assert refresh(100, (2000, 4000), shown) == [["sda1", "1024000", "1024000"]]  # the first query: since boot
    hidden = dict(options, **hide)
    if hide.get("unmount"):
        mounts.clear()
    assert refresh(102, stat_at_hide, hidden) == []
    if hide.get("unmount"):
        mounts.update(_mount_table("/dev/sda1", "/mnt/a"))
    assert refresh(104, (10000, 20000), shown) == [["sda1"] + expected]


@pytest.mark.parametrize("statvfs, kept", [
    ("hang", [["sda1", "TIMEOUT", "/mnt/a"]]),
    ("error", [["sda1", "ERROR", "/mnt/a"]]),
    ("answers", []),
])
def test_active_only_keeps_an_idle_devices_mount_that_failed(monkeypatch, statvfs, kept):
    # "A hung or failing mount: always show it" held only without -A: watch mode turns -A on after its first refresh,
    # and an idle device's failed mount row went with the device. Its unmounted sibling sda2 still goes.
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sda2"], mounts=_mount_table("/dev/sda1", "/mnt/a"))
    monkeypatch.setattr(statblk, "get_read_write_rate_throughput_iter", lambda p: iter(lambda: (0, 0), None))

    def usage(mountpoint, timeout=None, **k):
        if statvfs == "error":
            raise PermissionError(errno.EACCES, "denied")
        return None if statvfs == "hang" else (1000, 350, 650)

    monkeypatch.setattr(statblk, "get_statvfs_use_size", usage)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(output="NAME,FSUSE%,MOUNTPOINT", active_only=True, timeout=2)
    assert rows[1:] == kept


def test_unmounted_device_whose_sysfs_size_cannot_be_read_stays_with_a_blank_size(monkeypatch):
    # lsblk gave no size (it failed) and sysfs no longer answers: not read is not a size of 0 (1.63 dropped the row).
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/sdb"], mounts=defaultdict(list))
    monkeypatch.setattr(statblk, "read_size", lambda p: None if p.endswith("sdb") else 0)
    _patch_multicmd(monkeypatch, FakeCmdResult([], returncode=1))
    rows = statblk.get_drives_info(output="NAME,SIZE", timeout=2)
    assert rows[1:] == [["sdb", ""]]  # sda1's size was read as 0: hidden as before


def _hardware_and_virtual(tmp_path, monkeypatch):
    make_sysfs_block(tmp_path, "sda", size_sectors=1)  # physical: has device/
    make_sysfs_block(tmp_path, "loop0", size_sectors=1, with_device=False)
    _patch_linux_basics(monkeypatch, devices=["/dev/sda1", "/dev/loop0"], mounts=defaultdict(list))
    monkeypatch.setattr(
        statblk, "get_partition_parent_name", lambda p: {"/dev/sda1": "/dev/sda"}.get(p, p)
    )
    redirect_sys_class_block(tmp_path, monkeypatch)


def test_missing_smartctl_marks_hardware_disks(tmp_path, monkeypatch):
    _hardware_and_virtual(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", None)
    _patch_multicmd(monkeypatch, FakeCmdResult([], 0))
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert rows[1:] == [["loop0", ""], ["sda1", "NO SMARTCTL"]]


def test_smart_without_verdict_is_unknown(tmp_path, monkeypatch):
    _hardware_and_virtual(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    _patch_multicmd(monkeypatch, FakeCmdResult(
        ["/dev/sda: DELL or MegaRaid controller, please try adding '-d megaraid,N'"]
    ))
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert rows[1:] == [["loop0", ""], ["sda1", "UNKNOWN"]]


def test_sleeping_drive_shown_as_standby(tmp_path, monkeypatch):
    _hardware_and_virtual(tmp_path, monkeypatch)
    monkeypatch.setattr(statblk, "SMARTCTL_PATH", "/usr/sbin/smartctl")
    _patch_multicmd(monkeypatch, FakeCmdResult(["Device is in STANDBY mode, exit(2)"], returncode=2))
    rows = statblk.get_drives_info(output="NAME,SMART", timeout=2)
    assert rows[1:] == [["loop0", ""], ["sda1", "STANDBY"]]


def test_library_default_timeout_reaches_lsblk_as_no_limit(monkeypatch):
    # get_drives_info(timeout=None), the default, handed None to multiCMD, whose `timeout > 0` raised TypeError in
    # lsblk's thread: 1.60 printed its traceback and left UUID and the other lsblk-only columns blank. None now means
    # no limit, as 0 does.
    _patch_linux_basics(monkeypatch)
    fake = FakeCmdResult(['NAME="/dev/sda" SIZE="1000" SERIAL="SN123"'], 0)
    timeouts = []

    def run_command(command, timeout=0, **kwargs):
        timeouts.append(timeout)
        return fake

    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    monkeypatch.setattr(statblk.multiCMD, "format_bytes", lambda n, **k: str(n))
    rows = statblk.get_drives_info(output="NAME,SERIAL")
    assert timeouts == [0]
    assert fake.join_timeouts == [None]
    assert rows[1:] == [["sda1", "SN123"]]


@pytest.mark.parametrize("result, output, formated_only, unanswered", [
    (FakeCmdResult([], returncode=124), "NAME,FSTYPE", False, {"lsblk": 124}),  # stopped at --timeout
    (FakeCmdResult([], returncode=None, alive=True), "NAME,SERIAL", False, {"lsblk": 124}),  # running at the deadline
    (FakeCmdResult([], returncode=124), "NAME,SIZE", False, {}),  # SIZE and LABEL have sources of their own
    (FakeCmdResult([], returncode=1), "NAME,FSTYPE", False, {"lsblk": 1}),  # it failed
    (FakeCmdResult([], returncode=127), "NAME,UUID", False, {"lsblk": 127}),  # not installed
    (FakeCmdResult([], returncode=127), "NAME,LABEL", False, {}),
    (FakeCmdResult([], returncode=127), "NAME,SIZE", True, {"lsblk": 127}),  # -F needs FSTYPE without showing it
    (FakeCmdResult([], returncode=127), "NAME,FSUSE%", False, {}),  # no column needs lsblk: it does not run
    (FakeCmdResult(['NAME="/dev/sda1" FSTYPE="ext4"'], 0), "NAME,FSTYPE", False, {}),
])
def test_lsblk_that_did_not_answer_is_recorded(monkeypatch, result, output, formated_only, unanswered):
    _patch_linux_basics(monkeypatch)
    _patch_multicmd(monkeypatch, result)
    record, cut = {}, []
    statblk.get_drives_info(output=output, formated_only=formated_only, timeout=2, unanswered=record, cut=cut)
    assert record == unanswered
    assert cut == [c for c, rc in unanswered.items() if rc == 124]  # the 1.62 list: only what the timeout stopped


def test_get_blocks_skips_a_sysfs_entry_without_a_device_number(monkeypatch, tmp_path):
    # A hidden NVMe multipath path node (nvme3c3n1) is in /sys/class/block with no `dev` file, no /dev node, and lsblk
    # never lists it; 1.63 listed it as a row of its own, 1.64 lists it nowhere.
    monkeypatch.setattr(statblk, "IS_DARWIN", False)
    redirect_sys_class_block(tmp_path, monkeypatch)
    for name, has_dev in (("nvme3n1", True), ("nvme3c3n1", False), ("sda", True)):
        make_sysfs_block(tmp_path, name, size_sectors=8)
        if has_dev:
            (tmp_path / "sys" / "class" / "block" / name / "dev").write_text("259:0\n")
    fake = str(tmp_path / "sys" / "class" / "block")
    real_listdir = os.listdir
    monkeypatch.setattr(statblk.os, "listdir", lambda p: real_listdir(fake) if p == "/sys/class/block" else real_listdir(p))
    assert sorted(statblk.get_blocks()) == ["/dev/nvme3n1", "/dev/sda"]


def test_lsblk_is_asked_for_the_names_that_the_rows_go_by(monkeypatch):
    # What util-linux answers for a volume whose /dev/mapper name is a node and no link, by the columns it is asked for.
    _patch_linux_basics(monkeypatch, devices=["/dev/dm-7"], mounts=defaultdict(list))
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p)
    monkeypatch.setattr(statblk, "has_sysfs_device", lambda disk: False)
    says = {"KNAME": "/dev/dm-7", "NAME": "/dev/mapper/zz--vg-home", "SIZE": "1000", "FSTYPE": "ext4"}

    def run_command(command, **k):
        columns = command.split(" -o ")[1].split()[0].split(",")
        return FakeCmdResult([" ".join('%s="%s"' % (column, says.get(column, "")) for column in columns)], 0)
    monkeypatch.setattr(statblk.multiCMD, "run_command", run_command)
    assert statblk.get_drives_info(output="FSTYPE,SIZE", timeout=2, print_bytes=True)[1:] == [["ext4", "1000"]]
