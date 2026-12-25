"""Which device a Linux mount belongs to: the one the kernel has under the mount's number (mountinfo's major:minor, through
/sys/dev/block), and what --check says of a mounted filesystem whose disk has left the system. The devices are
test_check_real's: sda1 is mounted at /, sdb is healthy too unless a case says so."""
import os
import types

import pytest

import statblk
from fakes import redirect_sys_class_block
from test_check_real import _linux, _run, _run_tables

ROOT = "100 99 8:1 / / rw,relatime - ext4 /dev/sda1 rw\n"
# Real but for the names and the mount point: EL7's lines (kernel 3.10.0-1160.119.1) of three filesystems on a scsi_debug disk
# after the kernel had deleted it (its entries in /sys/class/block and /sys/dev/block and its nodes in /dev gone, statvfs
# still answering), and after a write had failed (ext4 and btrfs are ro then).
LOST = {
    "xfs": "85 40 8:17 / /scratch rw,relatime shared:67 - xfs /dev/sdzz1 rw,seclabel,attr2,inode64,noquota\n",
    "ext4": "87 40 8:18 / /scratch rw,relatime shared:69 - ext4 /dev/sdzz1 ro,seclabel,stripe=32,data=ordered\n",
    "btrfs, whose number is no disk's":
        "89 40 0:39 / /scratch rw,relatime shared:71 - btrfs /dev/sdzz1 ro,seclabel,ssd,space_cache,subvolid=5,subvol=/\n",
}
FULL = (1000, 960, 40)  # 96% used


def _host(monkeypatch, tmp_path, mountinfo, numbers=(("8:1", "sda1"),), failing="/dev/none"):
    """test_check_real's Linux host with these lines as its mountinfo, and its /sys/dev/block: (number, kernel name)."""
    run = _linux(monkeypatch, tmp_path, failing)
    (tmp_path / "mountinfo").write_text(mountinfo)
    links = tmp_path / "sys" / "dev" / "block"
    links.mkdir(parents=True)
    for number, name in numbers:
        device = tmp_path / "sys" / "devices" / name
        device.mkdir(parents=True)
        (links / number).symlink_to(os.path.relpath(str(device), str(links)))
    monkeypatch.setattr(statblk, "SYS_DEV_BLOCK", str(links), raising=False)
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p.startswith(("/dev/sda", "/dev/sdb")))
    return run


@pytest.mark.parametrize("argv", [[], ["-P"], ["-M"], ["-A"], ["-F"], ["-D", "sdzz"], ["scratch"]], ids=" ".join)
@pytest.mark.parametrize("line", sorted(LOST))
def test_a_mounted_filesystem_whose_disk_has_left_the_system_is_unknown(monkeypatch, capsys, tmp_path, line, argv):
    # Up to 1.72 it had no row (exit 0), and with -P one whose SMART was blank, which counts as healthy.
    run = _host(monkeypatch, tmp_path, ROOT + LOST[line])
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run) == (3, ["sdzz1"], "T\n", "")


def test_its_row_shows_what_the_kernel_remembers_of_it(monkeypatch, capsys, tmp_path):
    run = _host(monkeypatch, tmp_path, ROOT + LOST["xfs"])
    code, [table], _out, err = _run_tables(monkeypatch, capsys, ["-t", "2", "-b", "-o", "NAME,FSTYPE,SIZE,FSUSE%,MOUNTPOINT,SMART"],
                                           run)
    assert (code, err) == (0, "")
    assert table[-1] == ["sdzz1", "xfs", "1000", "35%", "/scratch", "UNKNOWN"]
    assert [row[0] for row in table[1:]] == ["sda", "sda1", "sdb", "sdb1", "sdzz1"]


def test_a_problem_beside_it_comes_first(monkeypatch, capsys, tmp_path):
    run = _host(monkeypatch, tmp_path, ROOT + LOST["xfs"], failing="/dev/sdb")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (1, ["sdb", "sdb1", "sdzz1"], "T\n", "")


@pytest.mark.parametrize("line", [
    "120 99 0:41 / /scratch rw - nfs4 server:/export rw\n",
    "120 99 0:41 / /scratch rw - fuse.portal /dev/zz-fuse rw\n",  # a FUSE mount may name anything
    "120 99 0:41 / /scratch rw - tmpfs tmpfs rw\n",
    "120 99 239:150 / /scratch rw - gpfs zz-gpfs rw\n",  # a cluster filesystem's own number, no /dev source
    "120 99 0:41 / /scratch rw - btrfs /dev/sdb1 rw\n",  # in sysfs, with or without a node (a container has none)
    "120 99 0:41 / /scratch rw - btrfs /dev/mapper/zz-root rw\n",  # a container sees no /dev/mapper of the host's
], ids=["nfs", "fuse", "tmpfs", "gpfs", "btrfs", "btrfs on lvm"])
def test_a_mount_that_no_lost_disk_holds_changes_nothing(monkeypatch, capsys, tmp_path, line):
    run = _host(monkeypatch, tmp_path, ROOT + line)
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (0, [], "", "")


def test_a_source_with_a_node_that_sysfs_does_not_list_is_not_a_lost_disk(monkeypatch, capsys, tmp_path):
    # GPFS makes a block node of its own, whose number no device in sysfs has.
    real_exists = os.path.exists
    monkeypatch.setattr(statblk.os.path, "exists", lambda p: p == "/dev/zz-gpfs" or real_exists(p))
    run = _host(monkeypatch, tmp_path, ROOT + "120 99 239:150 / /scratch rw - gpfs /dev/zz-gpfs rw\n")
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (0, [], "", "")


@pytest.mark.parametrize("source", ["/dev/root", "/dev/mapper/zz-root", "/dev/sdb1"])
def test_a_mount_belongs_to_the_device_of_its_number_whatever_its_source_is_called(monkeypatch, capsys, tmp_path, source):
    # /dev/root: a kernel that mounts its root itself, with no initramfs (cloud images, single-board computers); a
    # /dev/mapper name in a container that has no such link. Up to 1.72 `/` had no row there, and a full one exited 0.
    run = _host(monkeypatch, tmp_path, "100 99 8:1 / / rw,relatime - ext4 %s rw\n" % source)
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run, usage=FULL) == (1, ["sda1"], "T\n", "")
    code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-o", "NAME,MOUNTPOINT", "-t", "2"], run)
    assert ["sda1", "/"] in table


def test_a_mount_whose_number_is_not_in_sysfs_belongs_to_its_source(monkeypatch, capsys, tmp_path):
    run = _host(monkeypatch, tmp_path, ROOT, numbers=())
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run, usage=FULL) == (1, ["sda1"], "T\n", "")


@pytest.mark.parametrize("members, there, expected", [
    (["sdzz4"], ["sdzz4"], (0, [], "", "")),
    (["sdzz4"], [], (3, ["dm-0"], "T\n", "")),
    (["sdzz4", "sdzy4"], ["sdzy4"], (3, ["dm-0"], "T\n", "")),
], ids=["its disk is there", "its disk is gone", "one of two is gone"])
def test_a_volume_on_a_disk_that_has_left_the_system_is_unknown(monkeypatch, capsys, tmp_path, members, there, expected):
    # LVM, LUKS or RAID on a dead disk: the kernel keeps the device, its mount (EL7's line, as LOST's) and its link in
    # `slaves`, which then leads nowhere. Up to 1.72 its row had a blank SMART, which counts as healthy.
    line = "90 40 253:0 / /scratch rw,relatime shared:73 - ext4 /dev/mapper/vg-scratch ro,seclabel,stripe=32,data=ordered\n"
    run = _host(monkeypatch, tmp_path, ROOT + line, numbers=(("8:1", "sda1"), ("253:0", "dm-0")))
    monkeypatch.setattr(statblk, "get_blocks", lambda: ["/dev/sda", "/dev/sda1", "/dev/sdb", "/dev/sdb1", "/dev/dm-0"])
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p.startswith(("/dev/sda", "/dev/sdb", "/dev/dm-0")))
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p if p.startswith("/dev/dm") else p.rstrip("0123456789"))
    monkeypatch.setattr(statblk, "has_sysfs_device", lambda disk: not disk.startswith("/dev/dm"))
    slaves = tmp_path / "sys" / "class" / "block" / "dm-0" / "slaves"
    slaves.mkdir(parents=True)
    for name in members:
        disk = tmp_path / "sys" / "devices" / "block" / name
        (slaves / name).symlink_to(str(disk))
        if name in there:
            disk.mkdir(parents=True)
    redirect_sys_class_block(tmp_path, monkeypatch)
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == expected


@pytest.mark.parametrize("over, expected", [
    ((65, 1), (3, ["sdb1"], "T\n", "")),  # another filesystem is mounted over sdb1's
    ((8, 17), (0, [], "", "")),
], ids=["covered", "not covered"])
def test_a_mount_that_another_one_covers_is_not_judged_by_the_others_use(monkeypatch, capsys, tmp_path, over, expected):
    # statvfs goes by the path: up to 1.72 a covered mount's row showed the size and use of the filesystem over it.
    run = _host(monkeypatch, tmp_path, ROOT + "120 99 8:17 / /data rw,relatime - ext4 /dev/sdb1 rw\n",
                numbers=(("8:1", "sda1"), ("8:17", "sdb1")))
    real_stat = os.stat
    devices = {"/": os.makedev(8, 1), "/data": os.makedev(*over)}
    monkeypatch.setattr(statblk.os, "statvfs", lambda p: types.SimpleNamespace(
        f_frsize=4096, f_bsize=4096, f_blocks=1000, f_bfree=600, f_bavail=600))
    monkeypatch.setattr(statblk.os, "stat", lambda p, *a, **k: types.SimpleNamespace(st_dev=devices[p]) if p in devices
                        else real_stat(p, *a, **k))
    argv = ["--check", "-t", "2"]
    assert _run(monkeypatch, capsys, argv, run, usage=statblk.get_statvfs_use_size) == expected
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-o", "NAME,SIZE,FSUSE%", "-t", "2", "-b"], run,
                                             usage=statblk.get_statvfs_use_size)
    assert ["sda1", str(4096 * 1000), "40%"] in table
    assert (["sdb1", "", "ERROR"] if expected[0] else ["sdb1", str(4096 * 1000), "40%"]) in table
