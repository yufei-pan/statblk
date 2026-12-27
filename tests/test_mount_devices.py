"""Which device a Linux mount belongs to: the one the kernel has under the mount's number (mountinfo's major:minor, through
/sys/dev/block), and what --check says of a mounted filesystem whose disk has left the system. The devices are
test_check_real's: sda1 is mounted at /, sdb is healthy too unless a case says so."""
import errno
import os
import time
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


@pytest.fixture(autouse=True)
def _not_the_hosts_dev_root(monkeypatch):
    """A host may have /dev/root, a link to its root disk: a case with that source is one where it names no device."""
    real = statblk._real_device
    monkeypatch.setattr(statblk, "_real_device", lambda source: source if source == "/dev/root" else real(source))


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
        return types.SimpleNamespace(f_frsize=4096, f_bsize=4096, f_blocks=1000, f_bfree=600, f_bavail=600, f_files=0, f_ffree=0)
    monkeypatch.setattr(statblk.os, "statvfs", statvfs)
    monkeypatch.setattr(statblk.os, "stat", stat)


def test_a_mount_point_with_another_filesystem_is_named_in_quotes(tmp_path):
    there = tmp_path / "there\x1b[2J"
    there.mkdir()
    number = os.stat(str(there)).st_dev
    assert statblk.get_statvfs_use_size(str(there), dev=number)
    with pytest.raises(FileNotFoundError, match=r"there\\x1b\[2J'$"):  # (it goes to --debug)
        statblk.get_statvfs_use_size(str(there), dev=number + 1)


@pytest.mark.parametrize("argv", [[], ["-P"]], ids=" ".join)
def test_a_source_with_a_node_that_sysfs_does_not_list_is_not_a_lost_disk(monkeypatch, capsys, tmp_path, argv):
    # GPFS makes a block node of its own, whose number no device in sysfs has, nor need its files have it (st_dev).
    real_exists = os.path.exists
    monkeypatch.setattr(statblk.os.path, "exists", lambda p: p == "/dev/zz-gpfs" or real_exists(p))
    run = _host(monkeypatch, tmp_path, ROOT + "120 99 239:150 / /scratch rw - gpfs /dev/zz-gpfs rw\n")
    _numbers_and_use(monkeypatch, {"/": os.makedev(8, 1), "/scratch": os.makedev(0, 50)})
    argv = ["-t", "2"] + argv
    use = statblk.get_statvfs_use_size
    assert _run(monkeypatch, capsys, ["--check"] + argv, run, usage=use) == (0, [], "", "")
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, argv + ["-o", "NAME,FSUSE%"], run, usage=use)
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


@pytest.mark.parametrize("volumes, uuids, there, expected", [
    ({"dm-0": ["sdzz4"]}, {}, ["sdzz4"], (0, [], "", "")),
    ({"dm-0": ["sdzz4"]}, {}, [], (3, ["dm-0"], "T\n", "")),
    ({"dm-0": ["sdzz4", "sdzy4"]}, {}, ["sdzy4"], (3, ["dm-0"], "T\n", "")),
    ({"dm-0": ["dm-1"], "dm-1": ["sdzz4"]}, {}, ["sdzz4"], (0, [], "", "")),
    ({"dm-0": ["dm-1"], "dm-1": ["sdzz4"]}, {}, [], (3, ["dm-0"], "T\n", "")),
    ({"dm-0": ["md0p1"], "md0": ["sdzz4"]}, {}, ["md0p1"], (3, ["dm-0"], "T\n", "")),
    ({"dm-0": []}, {"dm-0": "mpath-353333330000007d0"}, [], (3, ["dm-0"], "T\n", "")),  # as measured, 1.73 exited 0
    ({"dm-0": ["sdzz4"]}, {"dm-0": "mpath-353333330000007d0"}, ["sdzz4"], (0, [], "", "")),
    ({"dm-0": ["dm-1"], "dm-1": []}, {"dm-0": "part1-mpath-1Linux_scsi_debug_2000", "dm-1": "mpath-1Linux_scsi_debug_2000"}, [],
     (3, ["dm-0"], "T\n", "")),
    ({"dm-0": []}, {"dm-0": "CRYPT-PLAIN-zero"}, [], (0, [], "", "")),  # no disk under it, and none lost: dm's zero or error target
], ids=["its disk is there", "its disk is gone", "one of two is gone", "LVM on LUKS", "LVM on LUKS, the disk is gone",
        "LVM on a partition of an array, the disk is gone", "multipath with no path left", "multipath with a path",
        "a partition of a multipath disk with no path left", "a volume on no disk"])
def test_a_volume_on_a_disk_that_has_left_the_system_is_unknown(monkeypatch, capsys, tmp_path, volumes, uuids, there, expected):
    # LVM, LUKS or RAID on a dead disk: the kernel keeps the device, its mount (EL7's line, as LOST's) and its link in
    # `slaves`, which then leads nowhere. Up to 1.72 its row had a blank SMART, which counts as healthy. -M: the mounted
    # volume itself says so, not only the one under it. A multipath disk with no path left has an empty `slaves`.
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
    for volume, uuid in uuids.items():
        (devices / volume / "dm").mkdir()
        (devices / volume / "dm" / "uuid").write_text(uuid + "\n")
    redirect_sys_class_block(tmp_path, monkeypatch)
    assert _run(monkeypatch, capsys, ["--check", "-M", "-t", "2"], run) == expected


SDB1 = "120 99 8:17 / /data rw,relatime - ext4 /dev/sdb1 rw\n"


ON_BTRFS = SDB1.replace("8:17", "0:41").replace("ext4", "btrfs")
GONE = FileNotFoundError(errno.ENOENT, "No such file or directory")


@pytest.mark.parametrize("lines, at_the_path, cell, expected", [
    (SDB1, os.makedev(8, 17), "40%", (0, [], "", "")),
    (ON_BTRFS, os.makedev(0, 42), "40%", (0, [], "", "")),  # a btrfs has numbers of its own: none to go by
    (SDB1 + "130 120 0:41 / /data rw - nfs4 server:/export rw\n", os.makedev(0, 41), "N/A", (0, [], "", "")),
    (SDB1, os.makedev(8, 1), "N/A", (0, [], "", "")),  # since the mounts were read: the path is the root filesystem's
    (SDB1, GONE, "N/A", (0, [], "", "")),
    (ON_BTRFS, GONE, "ERROR", (3, ["sdb1"], "T\n", "")),  # no number of a disk's says that it is one: a FUSE mount answers what it likes
    # an xfs that shut itself down: statvfs answers as before, stat does not (measured on kernels 3.10 and 6.1)
    (SDB1.replace("ext4", "xfs"), OSError(errno.EIO, "Input/output error"), "ERROR", (3, ["sdb1"], "T\n", "")),
], ids=["its own", "its own, btrfs", "covered", "unmounted", "unmounted, its folder gone", "nothing there", "stat fails"])
def test_a_mount_that_its_path_does_not_lead_to_is_not_judged(monkeypatch, capsys, tmp_path, lines, at_the_path, cell, expected):
    # statvfs goes by the path: up to 1.72 a covered mount's row showed, and was judged by, the use of the one over it.
    # Nothing on the host is ill then, so --check stays 0; the disk's SMART is judged as before.
    run = _host(monkeypatch, tmp_path, ROOT + lines, numbers=(("8:1", "sda1"), ("8:17", "sdb1")))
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
        (3, [], "", _no_value("FSUSE% or IUSE%")) if cell == "N/A" else expected)
    # -A: an idle device's mount goes, but for one that failed
    assert _run(monkeypatch, capsys, ["-A", "-t", "2"], run, usage=use)[1] == ["sdb1"] * (cell == "ERROR")


# Real but for the paths: what a kernel 7.0 listed after these mounts, one after the other, and which of them it reached by their
# mount points (the mnt_id of an open of each): 6 of the 11. 40 random stacks beside it agreed too, 84,000 mounts in all.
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
    # below another mount of the same parent, two of them, not beside one whose name begins alike ("-" sorts before "/")
    alike = ["%d 1 0:9 / %s rw - tmpfs t rw\n" % (n, point) for n, point in enumerate(["/a", "/a-b", "/a/b", "/ab", "/a-b/c", "/a/c"], 2)]
    assert statblk.covered_mounts(alike) == {"4", "6", "7"}


def test_of_two_mounts_at_one_place_a_path_reaches_the_first(monkeypatch, capsys, tmp_path):
    # As CentOS 7's kernel listed them, but for the names, where a tree propagates under a mount and its root is itself mounted over:
    # /a/x led to sdb1's filesystem, and sdb2's row had its use too. (Later kernels put the one on the other.)
    lines = ("89 95 0:40 / /a/x rw,relatime - btrfs /dev/sdb1 rw,seclabel\n"
             "93 100 0:43 / /m/x rw,relatime shared:69 - tmpfs under rw,seclabel\n"
             "94 93 0:44 / /m/x rw,relatime shared:70 - btrfs /dev/sdb2 rw,seclabel\n"
             "95 100 0:43 / /a/x rw,relatime master:69 - tmpfs under rw,seclabel\n"
             "96 95 0:44 / /a/x rw,relatime master:70 - btrfs /dev/sdb2 rw,seclabel\n")
    run = _host(monkeypatch, tmp_path, ROOT + lines)
    monkeypatch.setattr(statblk, "get_blocks", lambda: ["/dev/sda", "/dev/sda1", "/dev/sdb", "/dev/sdb1", "/dev/sdb2"])
    use = lambda path, **k: FULL if path == "/a/x" else (1000, 400, 600)  # noqa: E731
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run, usage=use) == (1, ["sdb1"], "T\n", "")
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-P", "-t", "2", "-o", "NAME,FSUSE%,MOUNTPOINT"], run, usage=use)
    assert sorted(row for row in table if "x" in row[2]) == [
        ["sdb1", "96%", "/a/x"], ["sdb2", "40%", "/m/x"], ["sdb2", "N/A", "/a/x"], ["under", "N/A", "/a/x"], ["under", "N/A", "/m/x"]]


def test_a_mount_point_very_far_down_takes_no_time():
    # The kernel lists a path of any length. The time is this process's own, so a loaded host adds none.
    deep = "/a" * 100000
    lines = [ROOT] + ["%d 100 0:9 / %s rw - tmpfs t rw\n" % (n, point) for n, point in ((101, deep), (102, deep[:-2]))]
    started = time.process_time()
    assert statblk.covered_mounts(lines) == {"101"}
    assert time.process_time() - started < 5


@pytest.mark.parametrize("maker, name", [(0, "sdb1"), (os.getuid(), "sdb1"), (os.getuid() + 1, "fuse.fuse2fs#/dev/sdb1")],
                         ids=["root", "this user", "another user"])
def test_a_fuse_mount_is_its_sources_where_root_or_this_user_made_it(monkeypatch, capsys, tmp_path, maker, name):
    run = _host(monkeypatch, tmp_path, ROOT + "120 99 0:41 / /m rw - fuse.fuse2fs /dev/sdb1 rw,user_id=%d,group_id=100\n" % maker)
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-P", "-t", "2", "-o", "NAME,MOUNTPOINT"], run)
    assert [row for row in table if row[0] in ("sdb1", name)] == ([["sdb1", ""]] if name != "sdb1" else []) + [[name, "/m"]]


@pytest.mark.parametrize("line, sources, argv, expected", [
    ("", ["/dev/sdb", "/dev/sdb1"], [], (1, ["sdb", "sdb1"], "T\n", "")),
    ("120 99 8:17 / /data rw - ext4 /dev/sdb1 rw\n", ["/dev/sdb1"], ["-B"], (1, ["sdb1"], "T\n", "")),
    ("120 99 0:41 / /data rw - btrfs /dev/root rw\n", ["/dev/sdb1"], [], (1, ["sdb1"], "T\n", "")),
    ("120 99 0:41 / /data rw - btrfs /dev/sdb1 rw\n", ["/dev/sdzz1"], [], (3, ["sdzz1"], "T\n", "")),
], ids=["a failing disk", "a full one, -B", "a full btrfs on /dev/root", "a btrfs that lost a disk"])
def test_another_users_fuse_mount_leaves_each_devices_rows_as_they_are(monkeypatch, capsys, tmp_path, line, sources, argv, expected):
    fuse = "".join("20%d 99 0:5%d / /m%d rw - fuse.x %s rw,user_id=%d,group_id=100\n" % (n, n, n, source, os.getuid() + 1)
                   for n, source in enumerate(sources))
    run = _host(monkeypatch, tmp_path, ROOT + line + fuse, numbers=(("8:1", "sda1"), ("8:17", "sdb1")),
                failing="/dev/none" if line else "/dev/sdb")
    _btrfs(monkeypatch, tmp_path, ({"sdb1": True, "sdzz1": False} if "/dev/sdzz1" in sources else {"sdb1": True}, 0))
    use = {"/": (1000, 400, 600), "/data": FULL if expected[0] == 1 else (1000, 400, 600)}
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run,
                usage=lambda path, **k: use.get(path, (0, 0, 0))) == expected  # (a mount that this user may not look into has no size)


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


def _btrfs(monkeypatch, tmp_path, *filesystems):
    """/sys/fs/btrfs with these: ({device: whether it is there}, how many it was mounted without). The links lead where sysfs's do."""
    top = tmp_path / "sys" / "fs" / "btrfs"
    (top / "features").mkdir(parents=True)
    for number, (devices, missing) in enumerate(filesystems):
        folder = top / ("0000000%d-0000-4000-8000-000000000000" % number)
        (folder / "devices").mkdir(parents=True)
        for name, there in devices.items():
            target = tmp_path / "sys" / "devices" / name
            if there:
                target.mkdir(parents=True, exist_ok=True)
            (folder / "devices" / name).symlink_to("../../../../devices/" + name)
        for devid in range(1, len(devices) + missing + 1):
            (folder / "devinfo" / str(devid)).mkdir(parents=True)
            (folder / "devinfo" / str(devid) / "missing").write_text("%d\n" % (devid > len(devices)))
    monkeypatch.setattr(statblk, "SYS_FS_BTRFS", str(top), raising=False)


BTRFS = "120 99 0:41 / /data rw,relatime - btrfs %s rw,space_cache=v2,subvolid=5,subvol=/\n"


@pytest.mark.parametrize("argv", [[], ["-P"], ["-M"], ["-A"], ["-F"], ["-D", "sdzz"], ["data"]], ids=" ".join)
@pytest.mark.parametrize("source, devices", [
    ("/dev/sdb1", {"sdb1": True, "sdzz1": False}),  # up to 1.73 only the disk the source names was looked at
    ("/dev/sdzz1", {"sdb1": True, "sdzz1": False}),
], ids=["another disk", "the source's disk"])
def test_a_btrfs_that_lost_one_of_its_disks_has_a_row_for_it(monkeypatch, capsys, tmp_path, argv, source, devices):
    run = _host(monkeypatch, tmp_path, ROOT + BTRFS % source)
    _btrfs(monkeypatch, tmp_path, (devices, 0))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run) == (3, ["sdzz1"], "T\n", "")
    if argv:
        return
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-t", "2", "-o", "NAME,FSTYPE,FSUSE%,MOUNTPOINT,SMART"], run)
    assert ["sdzz1", "btrfs", "35%", "/data", "UNKNOWN"] in table
    if source == "/dev/sdb1":
        assert ["sdb1", "btrfs", "35%", "/data", "OK"] in table


@pytest.mark.parametrize("source", ["/dev/root", "/dev/mapper/vg-oldname", "<missing\\040disk>"])
def test_a_btrfs_whose_source_is_no_device_has_the_row_of_a_disk_it_is_on(monkeypatch, capsys, tmp_path, source):
    # /dev/root: the kernel mounted it itself. A /dev/mapper name of the host's, in a container. A kernel (from 7.0's sources)
    # that took the first disk for missing. Up to 1.73 it had a row with -P only, so a full one exited 0.
    run = _host(monkeypatch, tmp_path, ROOT + BTRFS % source)
    _btrfs(monkeypatch, tmp_path, ({"sdb1": True}, 0))
    assert _run(monkeypatch, capsys, ["--check", "-t", "2", "-D", "sdb"], run, usage=FULL) == (1, ["sdb1"], "T\n", "")
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-P", "-t", "2", "-o", "NAME,MOUNTPOINT"], run)
    assert table[1:] == [["sda", ""], ["sda1", "/"], ["sdb", ""], ["sdb1", "/data"]]  # one row, not a second one under its source


@pytest.mark.parametrize("filesystems, sda1_there", [
    ([({"sdb1": True}, 0), ({"dm-7": True}, 0)], True),  # one of them mounted by another namespace (a container host's)
    ([({"sda1": True}, 0)], True),  # named: not the one
    ([], True),  # a kernel that lists no devices there, a container without /sys
    ([({"sdb1": True}, 0)], False),  # two sources that no device has, one filesystem
], ids=["two without a name", "none without a name", "nothing", "two sources that are no device"])
def test_a_btrfs_that_nothing_tells_apart_stays_under_its_source(monkeypatch, capsys, tmp_path, filesystems, sda1_there):
    mountinfo = (BTRFS % "/dev/sda1").replace("/data", "/").replace("0:41", "0:40") + BTRFS % "/dev/root"
    run = _host(monkeypatch, tmp_path, mountinfo)
    _btrfs(monkeypatch, tmp_path, *filesystems)
    (tmp_path / "sys" / "class" / "block").mkdir(parents=True)  # not the test host's
    if sda1_there:
        (tmp_path / "sys" / "class" / "block" / "sda1").mkdir()
    redirect_sys_class_block(tmp_path, monkeypatch)
    assert set(statblk.parseMount()) == {"/dev/sda1", "/dev/root"}
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (0, [], "", "")


@pytest.mark.parametrize("failing, cell", [("/dev/none", "DEGRADED"), ("/dev/sdb", "FAILED!")], ids=["disk OK", "disk failing"])
def test_a_btrfs_mounted_without_one_of_its_devices_is_degraded(monkeypatch, capsys, tmp_path, failing, cell):
    # `mount -o degraded`, as after a reboot without the dead disk: nothing but the filesystem knows of that one.
    run = _host(monkeypatch, tmp_path, ROOT + BTRFS % "/dev/sdb1", failing=failing)
    _btrfs(monkeypatch, tmp_path, ({"sdb1": True}, 1))
    names = ["sdb1"] if failing == "/dev/none" else ["sdb", "sdb1"]
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (1, names, "T\n", "")
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-t", "2", "-o", "NAME,SMART"], run)
    assert ["sdb1", cell] in table


def _ext4(monkeypatch, tmp_path, counts):
    """/sys/fs/ext4 with a folder for each device of counts, which gives its errors_count."""
    top = tmp_path / "sys" / "fs" / "ext4"
    (top / "features").mkdir(parents=True)
    for name, count in counts.items():
        (top / name).mkdir()
        (top / name / "errors_count").write_text("%d\n" % count)
    monkeypatch.setattr(statblk, "SYS_FS_EXT4", str(top), raising=False)


# What a kernel said of an ext4 after its disk answered a write with an error: its line of mountinfo, but for the names.
EXT4_READ_ONLY = {
    "kernel 3.10": "120 99 8:17 / /data rw,relatime shared:67 - ext4 /dev/sdb1 ro,seclabel,errors=remount-ro,data=ordered\n",
    "kernel 6.1": "120 99 8:17 / /data rw,relatime shared:169 - ext4 /dev/sdb1 rw,errors=remount-ro\n",
}
EXT4_NUMBERS = (("8:1", "sda1"), ("8:17", "sdb1"))


@pytest.mark.parametrize("argv", [[], ["-P"], ["-M"], ["-F"], ["-B"], ["-D", "sdb"], ["data"], ["-x", "FSUSE"]], ids=" ".join)
@pytest.mark.parametrize("kernel", sorted(EXT4_READ_ONLY))
def test_an_ext4_with_errors_is_a_problem(monkeypatch, capsys, tmp_path, kernel, argv):
    # Up to 1.74 it exited 0: its use still reads, and its disk may be healthy.
    run = _host(monkeypatch, tmp_path, ROOT + EXT4_READ_ONLY[kernel], numbers=EXT4_NUMBERS)
    _ext4(monkeypatch, tmp_path, {"sda1": 0, "sdb1": 24})
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run) == (1, ["sdb1"], "T\n", "")
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-t", "2", "-o", "NAME,FSUSE%,MOUNTPOINT,SMART"], run)
    assert table[1:] == [["sda", "", "", "OK"], ["sda1", "35%", "/", "OK"], ["sdb", "", "", "OK"], ["sdb1", "35%", "/data", "FS ERRORS"]]


@pytest.mark.parametrize("lines", [
    "120 99 8:17 / /data rw,relatime - ext4 /dev/sdb1 rw,errors=remount-ro\n",
    "120 99 8:17 / /data ro,relatime - ext4 /dev/sdb1 ro\n",  # mounted read-only on purpose, or an image that nobody can write to
    "120 99 8:17 / /data ro,relatime - ext4 /dev/sdb1 ro\n" "121 99 8:17 /a /srv rw,relatime - ext4 /dev/sdb1 ro\n",  # remounted so
    "120 99 8:17 / /data ro,relatime - ext4 /dev/sdb1 rw\n",  # a read-only bind mount
], ids=["written to", "read-only", "remounted read-only, and a bind mount", "a read-only bind mount"])
def test_an_ext4_that_is_read_only_on_purpose_has_no_errors(monkeypatch, capsys, tmp_path, lines):
    run = _host(monkeypatch, tmp_path, ROOT + lines, numbers=EXT4_NUMBERS)
    _ext4(monkeypatch, tmp_path, {"sda1": 0, "sdb1": 0})
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"], run) == (0, [], "", "")


@pytest.mark.parametrize("line, count, failing, argv, expected, cell", [
    ("", {"sdb1": 1}, "/dev/none", [], (1, ["sdb1"], "T\n", ""), ["sdb1", "FS ERRORS"]),
    (LOST["ext4"], {"sdzz1": 3}, "/dev/none", [], (1, ["sdzz1"], "T\n", ""), ["sdzz1", "FS ERRORS"]),
    (EXT4_READ_ONLY["kernel 6.1"], {"sdb1": 1}, "/dev/sdb", [], (1, ["sdb", "sdb1"], "T\n", ""), ["sdb1", "FAILED!"]),
    (EXT4_READ_ONLY["kernel 6.1"], {"sdb1": 1}, "/dev/none", ["-x", "SMART"], (0, [], "", ""), ["sdb1", "FS ERRORS"]),
], ids=["mounted in another namespace alone", "its disk has left the system", "its disk fails", "-x SMART"])
def test_an_ext4_with_errors_beside_other_faults(monkeypatch, capsys, tmp_path, line, count, failing, argv, expected, cell):
    run = _host(monkeypatch, tmp_path, ROOT + line, numbers=EXT4_NUMBERS, failing=failing)
    _ext4(monkeypatch, tmp_path, count)
    assert _run(monkeypatch, capsys, ["--check", "-t", "2"] + argv, run) == expected
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-t", "2", "-o", "NAME,SMART"], run)
    assert cell in table


def test_an_old_error_of_an_ext4_does_not_hide_that_its_array_is_degraded(monkeypatch, capsys, tmp_path):
    run = _host(monkeypatch, tmp_path, ROOT + EXT4_READ_ONLY["kernel 6.1"], numbers=EXT4_NUMBERS)
    _ext4(monkeypatch, tmp_path, {"sdb1": 1})
    monkeypatch.setattr(statblk, "lost_disks", lambda *a: {"/dev/sdb1": "DEGRADED"})  # (sdb1 stands for the array)
    code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["--check", "-t", "2", "-o", "NAME,SMART", "-x", "FSUSE"], run)
    assert (code, table[1:]) == (1, [["sdb1", "DEGRADED"]])


@pytest.mark.parametrize("degraded, missing_slave, expected", [
    ("0\n", False, (0, [], "", "")),
    ("1\n", False, (1, ["md0", "md0p1", "dm-0"], "T\n", "")),  # mdadm took the disk out as it left, or it failed and is in it still
    ("1\n", True, (1, ["md0", "md0p1", "dm-0"], "T\n", "")),  # before mdadm did
    (None, False, (0, [], "", "")),  # RAID 0 and linear have no such file
    (None, True, (3, ["md0", "md0p1", "dm-0"], "T\n", "")),
], ids=["whole", "degraded", "degraded, its link there", "not redundant", "not redundant, its disk gone"])
def test_an_array_that_runs_without_one_of_its_disks_is_degraded(monkeypatch, capsys, tmp_path, degraded, missing_slave, expected):
    # LVM on a partition of a RAID 1: md0's own row, md0p1's and the volume's say so, so that -M and a pattern do too
    line = "90 40 253:0 / /scratch rw,relatime shared:73 - xfs /dev/mapper/vg-scratch rw,attr2,inode64,noquota\n"
    run = _host(monkeypatch, tmp_path, ROOT + line, numbers=(("8:1", "sda1"), ("253:0", "dm-0")))
    listed = ["/dev/sda", "/dev/sda1", "/dev/sdb", "/dev/sdb1", "/dev/md0", "/dev/md0p1", "/dev/dm-0"]
    monkeypatch.setattr(statblk, "get_blocks", lambda: listed)
    monkeypatch.setattr(statblk, "is_block_device", lambda p: p in listed)
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: {"/dev/md0p1": "/dev/md0", "/dev/sda1": "/dev/sda",
                                                                         "/dev/sdb1": "/dev/sdb"}.get(p, p))
    monkeypatch.setattr(statblk, "has_sysfs_device", lambda disk: disk.startswith("/dev/sd"))
    devices = tmp_path / "sys" / "class" / "block"
    for name in ("sdb1", "md0p1", "md0/slaves", "md0/md", "dm-0/slaves"):
        (devices / name).mkdir(parents=True)
    (devices / "dm-0" / "slaves" / "md0p1").symlink_to(str(devices / "md0p1"))
    (devices / "md0" / "slaves" / "sdb1").symlink_to(str(devices / "sdb1"))
    if missing_slave:
        (devices / "md0" / "slaves" / "sdzz1").symlink_to(str(devices / "sdzz1"))
    if degraded:
        (devices / "md0" / "md" / "degraded").write_text(degraded)
    redirect_sys_class_block(tmp_path, monkeypatch)
    code, names, out, err = _run(monkeypatch, capsys, ["--check", "-t", "2"], run)
    assert (code, sorted(names), out, err) == (expected[0], sorted(expected[1]), expected[2], expected[3])
    assert _run(monkeypatch, capsys, ["--check", "-M", "-t", "2"], run) == (
        expected if not expected[0] else (expected[0], ["dm-0"], "T\n", ""))


# What LVM makes of a RAID 1 `vg/one` on two disks: a data and a metadata device for each, by name, with what is under it.
RAID1 = {"vg-one": ["vg-one_rmeta_0", "vg-one_rimage_0", "vg-one_rmeta_1", "vg-one_rimage_1"],
         "vg-one_rmeta_0": ["sda1"], "vg-one_rimage_0": ["sda1"], "vg-one_rmeta_1": ["sdb1"], "vg-one_rimage_1": ["sdb1"]}


@pytest.mark.parametrize("changed, degraded", [
    ({}, []),
    ({"vg-one_rmeta_1": ["vg-one_rmeta_1-missing_0_0"], "vg-one_rimage_1": ["vg-one_rimage_1-missing_0_0"],
      "vg-one_rmeta_1-missing_0_0": [], "vg-one_rimage_1-missing_0_0": []},
     ["vg-one", "vg-one_rimage_1", "vg-one_rimage_1-missing_0_0", "vg-one_rmeta_1", "vg-one_rmeta_1-missing_0_0"]),
    ({"vg-one_rmeta_1": [], "vg-one_rimage_1": []}, ["vg-one", "vg-one_rimage_1", "vg-one_rmeta_1"]),
    ({"vg-line": ["sda1", "vg-line-missing_0_1"], "vg-line-missing_0_1": []}, ["vg-line", "vg-line-missing_0_1"]),
    ({"vg-x--missing_0_0": ["sda1"], "vg-snap": ["vg-snap_vorigin", "sda1"], "vg-snap_vorigin": []}, []),
    ({"vg-one_rmeta_1-missing_0_0": [], "vg-one_rimage_1-missing_0_0": []}, []),
], ids=["whole", "activated without a disk", "the disk was taken out of the group", "not redundant, activated partial",
        "volumes that are called alike, or lie on a zero device", "the disk is back, and what stood in its place still there"])
def test_an_lvm_volume_that_was_activated_without_a_disk_is_degraded(monkeypatch, tmp_path, changed, degraded):
    # LVM activates a RAID so by itself (activation_mode = "degraded"), and up to 1.74 nothing said that it lacks a disk.
    volumes = dict(RAID1, **changed)
    numbers = {name: "dm-%d" % n for n, name in enumerate(volumes)}
    devices = tmp_path / "sys" / "class" / "block"
    for name in ("sda1", "sdb1"):
        (devices / name).mkdir(parents=True)
    for name in volumes:
        for folder in ("slaves", "holders", "dm"):
            (devices / numbers[name] / folder).mkdir(parents=True)
        (devices / numbers[name] / "dm" / "name").write_text(name + "\n")
    for name, below in volumes.items():
        for under in below:
            device = numbers.get(under, under)
            (devices / numbers[name] / "slaves" / device).symlink_to(str(devices / device))
            if under in numbers:
                (devices / device / "holders" / numbers[name]).symlink_to(str(devices / numbers[name]))
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p)
    redirect_sys_class_block(tmp_path, monkeypatch)
    assert statblk.lost_disks({}, ["/dev/" + number for number in numbers.values()]) == {
        "/dev/" + numbers[name]: "DEGRADED" for name in degraded}


def test_a_volume_on_a_degraded_array_and_a_lost_disk_reads_the_problem(monkeypatch, tmp_path):
    devices = tmp_path / "sys" / "class" / "block"
    for name in ("dm-0/slaves", "md0/md"):
        (devices / name).mkdir(parents=True)
    (devices / "md0" / "md" / "degraded").write_text("1\n")
    (devices / "dm-0" / "slaves" / "md0").symlink_to(str(devices / "md0"))
    (devices / "dm-0" / "slaves" / "sdzz1").symlink_to(str(devices / "sdzz1"))
    monkeypatch.setattr(statblk, "get_partition_parent_name", lambda p: p)
    redirect_sys_class_block(tmp_path, monkeypatch)
    assert statblk.lost_disks({}, ["/dev/md0", "/dev/dm-0"]) == {"/dev/md0": "DEGRADED", "/dev/dm-0": "DEGRADED"}


def test_a_btrfs_without_a_name_goes_to_a_disk_that_is_there(monkeypatch, capsys, tmp_path):
    # the disk it was named after has left, and a kernel that marks it missing has no name for it any more
    run = _host(monkeypatch, tmp_path, ROOT + BTRFS % "<missing\\040disk>")
    _btrfs(monkeypatch, tmp_path, ({"sdaa9": False, "sdb1": True}, 0))
    _code, [table], _out, _err = _run_tables(monkeypatch, capsys, ["-t", "2", "-o", "NAME,MOUNTPOINT,SMART"], run)
    assert table[1:] == [["sda", "", "OK"], ["sda1", "/", "OK"], ["sdaa9", "/data", "UNKNOWN"], ["sdb", "", "OK"],
                         ["sdb1", "/data", "OK"]]
