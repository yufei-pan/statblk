"""Which device a Linux mount belongs to: the one the kernel has under the mount's number (mountinfo's major:minor, through
/sys/dev/block), and what --check says of a mounted filesystem whose disk has left the system. The devices are
test_check_real's: sda1 is mounted at /, sdb is healthy too unless a case says so."""
import errno
import os
import types

import pytest

import statblk
from fakes import redirect_sys_class_block
from test_check_real import _linux, _no_value, _run, _run_tables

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
    "120 99 0:41 / /scratch rw - btrfs /dev/root rw\n",  # the kernel mounted it itself, and no udev rule told btrfs its name
], ids=["nfs", "fuse", "tmpfs", "gpfs", "btrfs", "btrfs on lvm", "btrfs, /dev/root"])
def test_a_mount_that_no_lost_disk_holds_changes_nothing(monkeypatch, capsys, tmp_path, line):
    run = _host(monkeypatch, tmp_path, ROOT + line)
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (0, [], "", "")


def test_nothing_is_lost_where_sysfs_lists_no_device(monkeypatch, capsys, tmp_path):
    run = _host(monkeypatch, tmp_path, LOST["xfs"])
    monkeypatch.setattr(statblk, "get_blocks", lambda: [])
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (
        3, [], "", "Nothing was checked: no block device is listed or shown.\n")


def _numbers_and_use(monkeypatch, devices):
    """Every mount 40% used; the st_dev of each path of devices, or the exception its stat raises (its statvfs too, where
    nothing is there)."""
    real_stat = os.stat

    def stat(path, *a, **k):
        if path not in devices:
            return real_stat(path, *a, **k)
        if isinstance(devices[path], Exception):
            raise devices[path]
        return types.SimpleNamespace(st_dev=devices[path])

    def statvfs(path):
        if isinstance(devices.get(path), FileNotFoundError):
            raise devices[path]
        return types.SimpleNamespace(f_frsize=4096, f_bsize=4096, f_blocks=1000, f_bfree=600, f_bavail=600)
    monkeypatch.setattr(statblk.os, "statvfs", statvfs)
    monkeypatch.setattr(statblk.os, "stat", stat)


def test_a_path_with_nothing_there_is_a_covered_mount_only_where_a_disk_holds_the_mount(tmp_path):
    gone = str(tmp_path / "gone")
    with pytest.raises(statblk.CoveredMount):
        statblk.get_statvfs_use_size(gone, dev=os.makedev(8, 17))
    with pytest.raises(FileNotFoundError):  # btrfs, a network mount: nothing says whose the path was
        statblk.get_statvfs_use_size(gone)


@pytest.mark.parametrize("argv", [[], ["-P"]], ids=" ".join)
def test_a_source_with_a_node_that_sysfs_does_not_list_is_not_a_lost_disk(monkeypatch, capsys, tmp_path, argv):
    # GPFS makes a block node of its own, whose number no device in sysfs has, nor need its files have it (st_dev).
    real_exists = os.path.exists
    monkeypatch.setattr(statblk.os.path, "exists", lambda p: p == "/dev/zz-gpfs" or real_exists(p))
    run = _host(monkeypatch, tmp_path, ROOT + "120 99 239:150 / /scratch rw - gpfs /dev/zz-gpfs rw\n")
    _numbers_and_use(monkeypatch, {"/": os.makedev(8, 1), "/scratch": os.makedev(0, 50)})
    argv = ["-t", "2"] + argv
    assert _run(monkeypatch, capsys, ["--check"] + argv, run, usage=statblk.get_statvfs_use_size) == (0, [], "", "")
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, argv + ["-o", "NAME,FSUSE%"], run,
                                             usage=statblk.get_statvfs_use_size)
    assert (["zz-gpfs", "40%"] in table) is ("-P" in argv)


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


@pytest.mark.parametrize("volumes, there, expected", [
    ({"dm-0": ["sdzz4"]}, ["sdzz4"], (0, [], "", "")),
    ({"dm-0": ["sdzz4"]}, [], (3, ["dm-0"], "T\n", "")),
    ({"dm-0": ["sdzz4", "sdzy4"]}, ["sdzy4"], (3, ["dm-0"], "T\n", "")),
    ({"dm-0": ["dm-1"], "dm-1": ["sdzz4"]}, ["sdzz4"], (0, [], "", "")),
    ({"dm-0": ["dm-1"], "dm-1": ["sdzz4"]}, [], (3, ["dm-0"], "T\n", "")),
    ({"dm-0": ["md0p1"], "md0": ["sdzz4"]}, ["md0p1"], (3, ["dm-0"], "T\n", "")),
], ids=["its disk is there", "its disk is gone", "one of two is gone", "LVM on LUKS", "LVM on LUKS, the disk is gone",
        "LVM on a partition of an array, the disk is gone"])
def test_a_volume_on_a_disk_that_has_left_the_system_is_unknown(monkeypatch, capsys, tmp_path, volumes, there, expected):
    # LVM, LUKS or RAID on a dead disk: the kernel keeps the device, its mount (EL7's line, as LOST's) and its link in
    # `slaves`, which then leads nowhere. Up to 1.72 its row had a blank SMART, which counts as healthy. -M: the mounted
    # volume itself says so, not only the one under it.
    line = "90 40 253:0 / /scratch rw,relatime shared:73 - ext4 /dev/mapper/vg-scratch ro,seclabel,stripe=32,data=ordered\n"
    run = _host(monkeypatch, tmp_path, ROOT + line, numbers=(("8:1", "sda1"), ("253:0", "dm-0")))
    monkeypatch.setattr(statblk, "get_blocks", lambda: ["/dev/sda", "/dev/sda1", "/dev/sdb", "/dev/sdb1"]
                        + ["/dev/" + name for name in volumes])
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p.startswith(("/dev/sda", "/dev/sdb", "/dev/dm-")))
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: "/dev/md0" if p.startswith("/dev/md") else p
                        if p.startswith("/dev/dm") else p.rstrip("0123456789"))
    monkeypatch.setattr(statblk, "has_sysfs_device", lambda disk: not disk.startswith("/dev/dm"))
    devices = tmp_path / "sys" / "class" / "block"
    for name in there:
        (devices / name).mkdir(parents=True)
    for volume, members in volumes.items():
        slaves = devices / volume / "slaves"
        slaves.mkdir(parents=True)
        for name in members:
            (slaves / name).symlink_to(str(devices / name))
    redirect_sys_class_block(tmp_path, monkeypatch)
    assert _run(monkeypatch, capsys, ["--check", "-M", "-t", "2"], run) == expected


@pytest.mark.parametrize("at_the_path, cell, expected", [
    (os.makedev(8, 17), "40%", (0, [], "", "")),
    (os.makedev(0, 41), "N/A", (0, [], "", "")),  # an NFS or autofs /home over the disk's own
    (os.makedev(8, 1), "N/A", (0, [], "", "")),  # unmounted since the mounts were read: the path is the root filesystem's
    (OSError(errno.ENOENT, "No such file or directory"), "N/A", (0, [], "", "")),  # under a mount on a folder above it
    (OSError(errno.EIO, "Input/output error"), "ERROR", (3, ["sdb1"], "T\n", "")),  # an xfs that shut itself down
], ids=["its own", "covered", "unmounted", "hidden", "stat fails"])
def test_a_mount_that_another_one_covers_is_not_judged_by_the_others_use(monkeypatch, capsys, tmp_path, at_the_path, cell,
                                                                         expected):
    # statvfs goes by the path: up to 1.72 a covered mount's row showed, and was judged by, the use of the one over it.
    # Nothing on the host is ill then, so --check stays 0; the disk's SMART is judged as before.
    run = _host(monkeypatch, tmp_path, ROOT + "120 99 8:17 / /data rw,relatime - ext4 /dev/sdb1 rw\n",
                numbers=(("8:1", "sda1"), ("8:17", "sdb1")))
    _numbers_and_use(monkeypatch, {"/": os.makedev(8, 1), "/data": at_the_path})
    use = statblk.get_statvfs_use_size
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run, usage=use) == expected
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-o", "NAME,SIZE,FSUSE%", "-t", "2", "-b"], run, usage=use)
    assert ["sda1", str(4096 * 1000), "40%"] in table
    assert ["sdb1", str(4096 * 1000) if cell == "40%" else "", cell] in table
    # the only row a pattern leaves: its disk's SMART is still judged; with no SMART beside it (-x here, a volume) N/A is nothing
    alone = ["--check", "-t", "2", "-D", "sdb1"]
    assert _run(monkeypatch, capsys, alone, run, usage=use) == expected
    assert _run(monkeypatch, capsys, alone + ["-x", "SMART"], run, usage=use) == (
        (3, [], "", _no_value("FSUSE%")) if cell == "N/A" else expected)
    # -A: an idle device's mount goes, but for one that failed
    assert _run(monkeypatch, capsys, ["-A", "-t", "2"], run, usage=use)[1] == ["sdb1"] * (cell == "ERROR")


# Real but for the paths: what a kernel 7.0 listed after these mounts, one after the other, and which of them it reached by their
# mount points (the mnt_id of an open of each): 7 of the 11. 40 random stacks beside it agreed too, 84,000 mounts in all.
STACKED = """\
6262 6261 0:183 / / rw,relatime - overlay overlay rw
6641 6262 0:215 / /w/data rw,relatime - tmpfs disk1 rw,uid=65534,gid=65534,inode64
6642 6641 0:247 / /w/data/below rw,relatime - tmpfs disk2 rw,uid=65534,gid=65534,inode64
6643 6262 0:257 / /w/plain rw,relatime - tmpfs disk3 rw,uid=65534,gid=65534,inode64
6644 6262 0:258 / /w/srv/data rw,relatime - tmpfs disk4 rw,uid=65534,gid=65534,inode64
6645 6641 0:345 / /w/data rw,relatime - tmpfs over1 rw,uid=65534,gid=65534,inode64
6646 6262 0:378 / /w/srv rw,relatime - tmpfs over2 rw,uid=65534,gid=65534,inode64
6647 6262 0:412 / /w/over rw,relatime - tmpfs under rw,uid=65534,gid=65534,inode64
6648 6647 0:413 / /w/over rw,relatime - tmpfs top rw,uid=65534,gid=65534,inode64
6649 6648 0:414 / /w/over/in rw,relatime - tmpfs in rw,uid=65534,gid=65534,inode64
6650 6262 0:415 / / rw,relatime - tmpfs slash rw,uid=65534,gid=65534,inode64
"""


def test_covered_mounts_are_those_the_kernel_does_not_reach():
    lines = STACKED.splitlines(True)
    names = {line.split()[0]: line.split()[8] for line in lines}
    assert sorted(names[mount] for mount in statblk.covered_mounts(lines)) == ["disk1", "disk2", "disk4", "slash", "under"]
    assert statblk.covered_mounts(["1 1 0:2 / / rw - rootfs rootfs rw\n"]) == set()  # its own parent: the first root of all
    # a unit that mounts the same thing again every hour, for a year
    pile = ["%d %d 0:9 / /a rw - tmpfs t rw\n" % (n, n - 1) for n in range(1, 8761)]
    assert statblk.covered_mounts(pile) == {str(n) for n in range(1, 8760)}


@pytest.mark.parametrize("over", [
    "130 120 0:50 / /data rw - nfs4 server:/export rw\n",
    "130 120 0:50 / /data rw - autofs /etc/auto.master rw,fd=7\n",  # not triggered: the table has no row for it
    "130 99 0:50 / /srv rw - tmpfs tmpfs rw\n",
], ids=["nfs", "autofs", "on a folder above"])
@pytest.mark.parametrize("line, argv, name", [
    ("120 99 0:41 / %s rw - btrfs /dev/sdb1 rw\n", [], "sdb1"),
    ("120 99 8:17 / %s rw - ext4 /dev/sdb1 rw\n", [], "sdb1"),
    ("120 99 0:42 / %s rw - zfs tank/data rw\n", ["-P"], "tank/data"),
], ids=["btrfs", "ext4", "zfs"])
def test_a_covered_mount_of_any_filesystem_is_not_asked_for_its_use(monkeypatch, capsys, tmp_path, over, line, argv, name):
    # Up to 1.73 btrfs, and with -P a network, memory or ZFS filesystem, had the SIZE and FSUSE% of the one on top, or ERROR
    # where nothing was at its path: exit 1 or 3 for a healthy one, 0 for a full one.
    point = "/srv/data" if "/srv" in over else "/data"
    run = _host(monkeypatch, tmp_path, ROOT + line % point + over, numbers=(("8:1", "sda1"), ("8:17", "sdb1")))

    def use(path, **k):
        assert path in ("/", "/data" if "nfs4" in over else "/srv"), "a covered mount was asked"
        return (1000, 400, 600) if path == "/" else FULL
    code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-o", "NAME,SIZE,FSUSE%,MOUNTPOINT", "-t", "2", "-b"] + argv,
                                            run, usage=use)
    assert [row for row in table if row[0] == name] == [[name, "", "N/A", point]]
    no_top = [arg for arg in argv if arg != "-P"]
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + no_top, run, usage=use) == (0, [], "", "")


def test_best_only_takes_a_mount_point_that_leads_to_the_filesystem(monkeypatch, capsys, tmp_path):
    # sdb1 is at /data, under an NFS mount, and at /srv/export/data: -B took the shortest, whose use nobody can read
    run = _host(monkeypatch, tmp_path, ROOT + "120 99 8:17 / /data rw - ext4 /dev/sdb1 rw\n"
                "121 99 8:17 / /srv/export/data rw - ext4 /dev/sdb1 rw\n" "130 120 0:50 / /data rw - nfs4 server:/export rw\n",
                numbers=(("8:1", "sda1"), ("8:17", "sdb1")))
    use = lambda path, **k: FULL if path == "/srv/export/data" else (1000, 400, 600)  # noqa: E731
    assert _run(monkeypatch, capsys, ["--check", "-B", "-t", "2"], run, usage=use) == (1, ["sdb1"], "T\n", "")
