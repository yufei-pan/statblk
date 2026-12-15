import os
import time as real_time


class FakeClock:
    """statblk.time with a clock the test moves: .now is the wall clock, time() (start it where the test likes: a
    FakeCmdResult's start_time is on it), and monotonic() is the same moment on a clock of its own, `monotonic_offset`
    seconds from it, as on a real host (the wall clock counts from 1970, the monotonic one from the boot). Both move
    together, and a join of a FakeCmdResult that is still running moves them on, as waiting would. What the outcome of
    a smartctl at the deadline depends on is then set, never measured, and a time() read where monotonic() was meant
    (or the other way) gives a time that is 600 s off. Anything else (sleep, clock_gettime) is the real time module's."""

    def __init__(self, now=1000.0, monotonic_offset=-600.0):
        self.now = now
        self.monotonic_offset = monotonic_offset

    def time(self):
        return self.now

    def monotonic(self):
        return self.now + self.monotonic_offset

    def __getattr__(self, name):
        return getattr(real_time, name)


class FakeCmdResult:
    """A multiCMD Task. alive=True: its thread is still running; join(timeout) then waits the whole timeout (on `clock`,
    when given) unless it ends within it: at `ends_at` on the clock it is not alive, with the stdout and returncode given.
    Once stopped (Task.stop) a join ends it at once, the clock not moved, as multiCMD's kill path ends a command that can
    be killed (milliseconds; the fake rounds them to none). unkillable: a command no signal reaches (uninterruptible I/O on
    a dying disk): a join after the stop waits its whole timeout on `clock` and it stays alive, as multiCMD's kill path
    (2.01 s at most) and then its readers' join (1 s more), together, outlast the wait of the refresh's end
    (statblk.STOP_SMARTCTL_WAIT, 2.5 s): neither does alone."""

    def __init__(self, stdout=None, returncode=0, alive=False, start_time=None, clock=None, ends_at=None, unkillable=False):
        self.stdout = list(stdout or [])
        self.returncode = returncode
        self.join_timeouts = []
        self.alive = alive
        self.thread = self
        # multiCMD's Task.start_time: time.time() when the command started, None until then (a start that waits for
        # a free file descriptor, multiCMD 1.81 and later). Matters only to a command still running at the deadline.
        self.start_time = start_time
        # Task.stop: set to stop the command, or keep it from starting
        self.stop = False
        self.clock = clock
        self.ends_at = ends_at
        self.unkillable = unkillable
        # self.stop as it was at the first join, which is not always a row's: a row that is read joins first, one that
        # is not read (-M, a -D pattern) is first joined by the end of the refresh, once stopped
        self.stop_at_join = None
        # the timeouts of the joins that came once it was stopped (not in join_timeouts): the end of a refresh waits for
        # the smartctl it stopped (statblk.stop_smartctl)
        self.stopped_joins = []
        # the clock's time at the first of those joins, when `clock` is given: when the end of the refresh began its wait
        self.first_stopped_join_at = None

    def join(self, timeout=None):
        if self.stop_at_join is None:
            self.stop_at_join = self.stop
        if self.stop:
            self.stopped_joins.append(timeout)
            if self.clock is not None and self.first_stopped_join_at is None:
                self.first_stopped_join_at = self.clock.now
            if self.unkillable:
                if self.clock is not None:
                    self.clock.now += timeout
                return
            # multiCMD ends a stopped command that can be killed within milliseconds (its kill path; the fake rounds them
            # to none, and one that never started ends the same way): the clock does not move
            self.alive = False
            return
        self.join_timeouts.append(timeout)
        if self.clock is not None and self.alive:
            now = self.clock.now
            if self.ends_at is not None and self.ends_at <= now + timeout:
                self.clock.now = max(now, self.ends_at)
                self.alive = False
            else:
                self.clock.now = now + timeout

    def is_alive(self):
        return self.alive


def redirect_sys_class_block(tmp_path, monkeypatch):
    """Point hardcoded /sys/class/block joins at tmp_path/sys/class/block."""
    fake = str(tmp_path / "sys" / "class" / "block")
    real_join = os.path.join

    def join(a, *parts):
        if a == "/sys/class/block":
            return real_join(fake, *parts)
        return real_join(a, *parts)

    monkeypatch.setattr(os.path, "join", join)


LSBLK_PAIRS_SAMPLE = [
    'NAME="/dev/sda1" SIZE="1073741824" FSTYPE="ext4" UUID="u-1" LABEL="boot vol"',
    'NAME="/dev/sda2" SIZE="0" FSTYPE="" UUID="" LABEL=""',
]

MOUNTINFO_SAMPLE = [
    "998 997 0:34 /root / rw,relatime - btrfs /dev/sda3 rw",
    "100 99 8:1 / /mnt/data rw - ext4 /dev/sda1 rw",
]

DARWIN_MOUNT_SAMPLE = [
    "/dev/disk3s1 on / (apfs, local, journaled)",
]

def load_macos26():
    """The test Mac's own `ls /dev`, `mount` and `diskutil info -all` (macOS 26.6.2, Apple silicon, 2026-11-16), with
    its UUIDs, volume names and OS snapshot hash replaced: (/dev/disk* nodes, mount lines, diskutil lines). 20 devices:
    disk0 is the physical SSD (no filesystem), disk3 the APFS container whose volumes hold / and the data."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "macos26.txt"), encoding="utf-8") as f:
        raw = f.read()
    dev, rest = raw.split("---DEV\n", 1)[1].split("---MOUNT\n", 1)
    mount, diskutil = rest.split("---DISKUTIL\n", 1)
    return ["/dev/" + name for name in dev.split()], mount.splitlines(), diskutil.splitlines()


MACOS26_DEV, MACOS26_MOUNT, MACOS26_DISKUTIL = load_macos26()


def make_sysfs_block(
    tmp_path,
    name,
    *,
    size_sectors,
    stat_fields=None,
    hw_sector_size=512,
    is_partition=False,
    model=None,
    serial=None,
    discard_max_bytes=0,
    with_device=True,
):
    """Create tmp_path/sys/class/block/<name>/ ... and return that block path."""
    block = tmp_path / "sys" / "class" / "block" / name
    block.mkdir(parents=True)
    (block / "size").write_text(str(size_sectors))
    queue = block / "queue"
    queue.mkdir()
    (queue / "hw_sector_size").write_text(str(hw_sector_size))
    (queue / "logical_block_size").write_text(str(hw_sector_size))
    (queue / "discard_max_bytes").write_text(str(discard_max_bytes))
    if is_partition:
        (block / "partition").write_text("1")
    if stat_fields is not None:
        (block / "stat").write_text(" ".join(str(x) for x in stat_fields) + "\n")
    if not with_device:
        return block
    device = block / "device"
    device.mkdir()
    if model is not None:
        (device / "model").write_text(model)
    if serial is not None:
        (device / "serial").write_text(serial)
    return block


def make_proc_process(proc, pid, argv, age, *, comm="smartctl", boot=1000, uptime=None):
    """Add proc/<pid>/{cmdline,stat} for a process that started `age` seconds ago.

    `boot` is the seconds-since-boot the test patches in as statblk._boot_seconds;
    `uptime` is what /proc/uptime says (lxcfs: a container's own, not the host's).
    """
    d = proc / str(pid)
    d.mkdir(parents=True)
    (proc / "uptime").write_text("%d 3000.00\n" % (boot if uptime is None else uptime))
    (d / "cmdline").write_bytes("\0".join(argv).encode() + b"\0")
    ticks = int((boot - age) * os.sysconf("SC_CLK_TCK"))
    # field 3 is the state, fields 4..21 are zeros here; starttime is field 22
    (d / "stat").write_text("%d (%s) D %s%d 0 0\n" % (pid, comm, "0 " * 18, ticks))
    return d
