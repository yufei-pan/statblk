# statblk

Gather disk and partition information for block devices and print it as a table or JSON.

Supports **Linux** and **macOS**.

## Install

From PyPI:

```bash
pip install statblk
```

From a clone of this repository:

```bash
pip install .
```

Optional shell tab completion:

```bash
pip install 'statblk[completion]'
```

Requires **Python 3.6+**. statblk carries a copy of [multiCMD](https://pypi.org/project/multiCMD/) (1.87): an installed multiCMD is used when it is at least as new, the copy otherwise.

## Quick start

```bash
statblk
statblk -j                    # JSON output (rows, header first)
statblk -J                    # JSON objects with numeric sizes/rates
statblk -o NAME,SIZE,MOUNTPOINT
statblk sda nvme              # filter rows matching sda or nvme
statblk 2                     # refresh every 2 seconds (watch mode)
```

## Output columns

By default every column that has data is shown, but for `IUSE%` and, on a narrow terminal, `UUID`, `SERIAL` and `MODEL`, as said below (a column that is empty for every row, such as `LABEL` when nothing is labelled, is hidden from the table):

| Column | Description |
|--------|-------------|
| `NAME` | Block device name (device-mapper devices show their `/dev/mapper` name, e.g. `pve-root`) |
| `FSTYPE` | Filesystem type |
| `SIZE` | Device or filesystem size |
| `FSUSE%` | Filesystem space used (mounted entries); `TIMEOUT` for a mount that didn't answer (e.g. dead NFS server), `ERROR` for one whose `statvfs` failed (e.g. `EIO`, a directory you cannot search): both have no `SIZE`; `N/A` where there is nothing to judge: an image that was made full (ISO 9660, read-only UDF, squashfs, erofs, cramfs; on macOS any medium nobody can write to, such as a compressed `.dmg`), macOS's `/dev`, or, on Linux, a filesystem that another mount covers or hides (no `SIZE`) |
| `MOUNTPOINT` | Mount path |
| `SMART` | SMART health: `OK`, `STANDBY` (spun-down drive, not woken), a failure such as `FAILED!`, `TIMEOUT` (smartctl stuck, or an earlier one on the disk still is), or why it couldn't be read (`NO SMARTCTL`, `DENIED`, `UNKNOWN`). Blank for devices without SMART (loop, dm, md, zram, nbd, on Linux a CD or DVD drive, on macOS a mounted disk image). On Linux also what became of a disk that is gone: `UNKNOWN` for one that left the system while a filesystem on it was mounted, for an LVM, LUKS or md device on it, and for a multipath disk with no path left; `DEGRADED` for an md array that runs without one of its disks and for a volume on one, for an LVM RAID that was activated without one, and for a btrfs that was mounted without one (Linux 5.6 and later tell); `FS ERRORS` for a mounted ext4 in which the kernel has found an error since its last whole `e2fsck` |
| `LABEL` | Volume label |
| `UUID` | Filesystem UUID |
| `MODEL` | Drive model (from udev via `lsblk`, sysfs fallback) |
| `SERIAL` | Drive serial (from udev via `lsblk`, sysfs fallback) |
| `DISCARD` | TRIM / discard support |
| `READ` | Read throughput: the device's since-boot average on the first query, the live rate on later watch refreshes (see [READ / WRITE numbers](#read--write-numbers)) |
| `WRITE` | Write throughput, same as `READ` |
| `IUSE%` | Inodes used, as `df -i` counts them: at 100% a filesystem takes no new file, however much space is free. Blank where the filesystem has no limit to them, or gives none to go by (btrfs, FAT, exFAT, the kernel's NTFS, Ceph, GPFS, and on macOS); `N/A` on a filesystem that is read-only and on a covered mount; `TIMEOUT` and `ERROR` as in `FSUSE%`. The default table shows this column only when one is at `--max_use` (90%) or above; naming it with `-o`, or `--show_empty_columns`, shows it always |

Use `-o` / `--output` to select columns (comma-separated) or `-x` / `--exclude` to omit columns. `FSUSE%` and `IUSE%` are also taken without their `%` (`-x IUSE`): in a crontab `%` needs a backslash. Columns named with `-o` are always shown, even when empty; `--show_empty_columns` keeps empty columns in the default view. JSON output (`-j` / `-J`) always includes every selected column, `IUSE%` too. Where the default columns do not fit a terminal even with `NAME` and `SMART` whole (up to 32 characters) and the rest cut to their headings, `UUID`, then `SERIAL`, then `MODEL` are left out of the table, as far as it takes. `-R` keeps every column, so do the columns named with `-o` (`-o all` is the default view), and so does a table that is not cut to a width (a pipe or a file, without `COLUMNS`).

### READ / WRITE numbers

The first query (a single run, or the first refresh of watch mode) does **not** show a real-time rate. It shows each device's **average since boot**: bytes read (or written) since boot divided by the time the kernel spent on reads (or writes) since boot. Idle time is left out, so the number describes the device's work pattern, how fast it typically moves data when it is working, rather than what it is doing at this moment. For example:

- a parity drive that mostly does long sequential syncs and scrubs shows a high READ (e.g. 150 MiB/s) even while it sits idle;
- a snap or disk image written once at install time can show a very high WRITE (e.g. 1 GiB/s), because all of its writes happened in one short burst;
- a device with no I/O since boot shows `0 B/s`, so `-A` on a single run lists the devices that have done any I/O since boot. One that moved bytes in 0 ms of counted time has no rate to show (every md array on an older kernel, such as CentOS 7's 3.10, which counts no time for them): it is blank, and `-A` lists it too.

The kernel counts the time of every request separately, so a device with many requests in flight at once (e.g. NVMe under load) reports more busy time than wall-clock time, and its average reads lower than its real transfer speed. The kernel gives that time in 32 bits of milliseconds, which start again from 0 after 49.7 days of such time (a disk with many requests in flight gets there in fewer days): from then on the average reads too high.

From the second watch refresh on, READ / WRITE are **live rates**: bytes transferred during the last interval divided by the wall-clock time of that interval. `-J` gives the same values as bytes per second. READ / WRITE are blank (`null` in `-J`) where statblk has none to read: on macOS, for a `-P` filesystem (it has no device), for a device whose `stat` cannot be read, for a partition of an NVMe disk under the kernel's own multipath (the kernel counts only the whole disk's I/O there), on a first query for a direction that moved bytes in 0 ms, and, for the direction whose counter went back (the other keeps its rate), for one refresh after the counter went back between two samples of the device (it was removed and added again under its name in between, or the counter wrapped). A device that `/sys/class/block` stops listing for one refresh starts over when it returns: it shows its since-boot average again, as the first query does. A device the table only hides keeps its counter: it shows the rate over the last interval (`-A` and patterns still sample it). `-M` does not sample an unmounted device: when it is mounted again it shows the rate over the whole gap since its last sample, or its since-boot average if it was never sampled. `-D` hides a device for the whole run.

## Options

### Output format

| Flag | Description |
|------|-------------|
| `-j`, `--json` | Print JSON instead of a table (list of rows, header first; values as displayed) |
| `-J`, `--json_objects` | Print JSON as a list of objects: `SIZE`/`READ`/`WRITE` in bytes and `FSUSE%` and `IUSE%` as integers (`null` when unavailable) |
| `-b`, `--bytes` | Print sizes and throughput as raw byte counts |
| `-H`, `--si` | Use powers of 1000 (SI) instead of 1024 for sizes |
| `-R`, `--full` | Do not truncate long values to the terminal's width (without it `NAME` and `SMART` are still not cut below 32 characters; a table that goes to a pipe or a file is whole anyway, unless `COLUMNS` is in the environment, as under `watch`), and show each `NAME` as its full path |
| `-o`, `--output` | Columns to include (default: all with data) |
| `-x`, `--exclude` | Columns to omit |
| `--show_empty_columns` | Keep columns that are empty for every row in the table |

### Filtering

| Flag | Description |
|------|-------------|
| `filter_patterns …` | Show rows matching any pattern (regex; one that is not valid ends the run at once with exit `2`, `3` with `--check`) |
| `-D`, `--match_devname_only` | Apply patterns to the device's names only, not to the other cells: its path, its kernel name and the name `NAME` shows (`/dev/sda` and `sda`; a device-mapper device `/dev/dm-0`, `dm-0`, `/dev/mapper/<name>` and `<name>`): `-D sda` matches the disk and its partitions, `-D '^sda$'` and `-D '^/dev/sda$'` the disk only |
| `-v`, `--invert_match` | Invert pattern match: keep the rows where no cell matches (with no pattern, or one that matches every cell such as `''` or `.*`, only the header is left; `--check` then exits `3`) |
| `-F`, `-fo`, `--formated_only` | Only entries with a filesystem type (one whose type could not be read stays, `FSTYPE` blank) |
| `-M`, `-mo`, `--mounted_only` | Only mounted devices |
| `-B`, `-bo`, `--best_only` | Shortest mount point per device (of those that no other mount covers, where there is one) |
| `-A`, `-ao`, `--active_only` | Only devices with read/write activity (since boot on the first query, during the last interval on later watch refreshes); a row whose READ or WRITE could not be read stays (every row on macOS, a `-P` filesystem, a partition of an NVMe disk under the kernel's own multipath, a device whose `stat` cannot be read or whose counter just went back, or, on the first query, one with bytes moved in 0 ms), and so does a mount whose `FSUSE%` is `ERROR` or `TIMEOUT` |
| `-P`, `--pseudo` | Include filesystems that are on no block device of this host (tmpfs, nfs, cifs, zfs datasets, …) |
| `--show_zero_size_devices` | Include zero-size devices |
| `--show_squashfs` | Include squashfs images on loop devices (snaps, AppImages), hidden by default |

### Runtime

| Flag | Description |
|------|-------------|
| `-t`, `--timeout` | Time budget per refresh in seconds for `lsblk`, `smartctl` and `statvfs`, from once `--sudo` has signed in (a smartctl that had to wait to start gets its own from its start, so a refresh can run one more budget past its deadline); on macOS, how long `diskutil` and `mount` may each go without output (default: 2, with `--check` 30; fractions allowed; 0: no limit, but a disk reads `TIMEOUT` while another smartctl of root's or yours has run on it over 60 s). A command it stops (`lsblk`, `diskutil`, `mount`) is named on stderr, with what it leaves missing, and so is one that is not found or fails (with `--check`, only when the run exits `1` or `3`) |
| `-w`, `--watch SECONDS` | Repeat output every SECONDS (watch mode; fractions allowed, e.g. `0.5`) |
| `--check` | Health check: print only the rows that need attention (exit 1 problem, 3 unknown), or print nothing (`-j`: the header row, `-J`: `[]`) and exit 0 when healthy; a run left nothing to judge exits 3 with why on stderr (see [Health check](#health-check)) |
| `--max_use PCT` | FSUSE% or IUSE% at or above which `--check` reports a filesystem, and at which a table shows `IUSE%` (default: 90) |
| `--sudo` | Run `smartctl` via `sudo` (needed for SMART on many systems): every disk's in one call, so a refresh signs in once (one `sudo -v`); `lsblk`, `diskutil` and `mount` run as you (an `lsblk` built without libudev then leaves an unmounted filesystem's `FSTYPE` blank, `UUID` and `LABEL` too where /dev/disk has no links: run statblk as root there). With no terminal (cron, `ssh` without `-t`) sudo cannot ask for a password, so run as root or as a user whose sudo rules are all NOPASSWD: a password rule makes `sudo -v` fail, which prints sudo's refusal and may count as a failed login, and SMART reads `UNKNOWN` or `TIMEOUT` where `smartctl` itself needs the password ([docs/limitations.md](docs/limitations.md)). `smartctl` is also looked up in `/usr/sbin`, `/sbin`, `/usr/local/sbin` and Homebrew's folders when it isn't on `PATH` |
| `--debug` | Print suppressed exceptions to stderr |
| `-V`, `--version` | Show version and exit |

### Watch mode

Prefer `-w` / `--watch`, which also takes fractions. A trailing integer positional still works the same as before (whole seconds only, so a pattern like `0.5` stays a filter):

```bash
statblk -w 5       # update every 5 seconds
statblk -w 0.5     # twice a second
statblk 5          # same (trailing integer)
statblk sda 3      # filter to sda, refresh every 3 seconds
statblk -w 3 sda   # same with explicit flag (flag wins if both are given)
```

Each table refresh starts with a `watch(1)`-style header, `Every 2s on <hostname>: <date time>`. On a terminal the screen is redrawn in place; when output is piped or redirected every refresh is kept, so the log reads top to bottom. With `-j` / `-J`, watch mode prints one compact JSON document per line (NDJSON) so a reader can parse each refresh as it arrives; single-run JSON stays indented.

The first table shows each device's since-boot READ / WRITE average and later refreshes show live rates (see [READ / WRITE numbers](#read--write-numbers)). After the first refresh, `--active_only` is enabled automatically so only busy devices are shown (with the rows it keeps anyway: every row on macOS, the `-P` filesystems, a row whose READ or WRITE could not be read, a mount whose `FSUSE%` is `ERROR` or `TIMEOUT`), unless you gave filter patterns: devices you named stay on screen even while idle. Each refresh re-reads mounts, labels, UUIDs, sizes, and per-drive sysfs info such as model/serial, so hot-swapped drives show up correctly (a device listed at every refresh keeps its live rate; one that `/sys/class/block` stops listing for a refresh starts over when it returns, see [READ / WRITE numbers](#read--write-numbers)). Press Ctrl-C to stop (exit status 130).

If a filter pattern looks like a number, append `0` so it is not treated as the refresh interval (or use `-w` and keep the number as a filter):

```bash
statblk nvme0 0    # match nvme0, single run (no watch)
statblk -w 0 nvme0 # same via flag
```

### Health check

`--check` runs once and prints only the rows that need attention; when everything is healthy it prints nothing (with `-j`, the header row alone; with `-J`, `[]`; as in 1.61), so cron only mails on trouble. Exit status:

| Exit | Meaning |
|------|---------|
| `0` | Healthy (no rows printed). A `STANDBY` drive counts as healthy: it is checked on the next run that finds it awake |
| `1` | Problem: `FSUSE%` or `IUSE%` at or above `--max_use` (default 90) or `TIMEOUT` (hung mount), or `SMART` reporting a failure — `FAILED!`, a vendor failure string, `TIMEOUT` (smartctl stuck on the disk), `DEGRADED` (an md array that runs without one of its disks, an LVM RAID that was activated without one, or a btrfs that was mounted without one, Linux 5.6 and later) or `FS ERRORS` (a mounted ext4 in which the kernel has found an error, Linux) |
| `3` | Unknown: no problem found, but SMART couldn't be read on a disk — `NO SMARTCTL` (install smartmontools), `DENIED` (run as root or with `--sudo`) or `UNKNOWN` (no verdict, e.g. a disk behind a RAID controller; or a mounted filesystem or a volume whose disk has left the system) — or a mount's `FSUSE%` is `ERROR` (its disk's SMART still counts: a failing one is a problem), or a command that can hide what the check reads did not answer in full (see below), or nothing could be checked: `-x` leaves out both `FSUSE%` and `SMART`, or the table has no row to judge (the filters leave none, or no block device is listed or shown), or no row holds a value in a checked column (said on stderr) |

A problem beats an unknown, and both kinds of rows are listed. A check waits up to 30 s for what does not answer, where a table waits 2: a healthy disk that is busy, with a scrub for one, can keep smartctl waiting for longer than that. On a healthy host it ends as soon as the last answer is in; `-t` sets another limit (`-t 2` for a monitoring agent that gives up earlier). A command that did not answer in full (stopped by `--timeout`, not found, or failed) counts only when the check depends on it: `mount` on macOS (FSUSE%, and with `-M` which disks are mounted: the disks it did not list are missing from the table too), a `/proc/self/mountinfo` that cannot be read on Linux, or any command when a pattern (not `-D`) filters the rows (`lsblk` only when FSTYPE, UUID, MODEL or SERIAL is collected). It is named on stderr, after the rows, only when the run exits `1` or `3`. Exit `3` exists so that a check that could not look, or was left nothing to judge, never looks like "healthy" in a sweep. The table decides, not the filters: when no data row is left to judge, the run says `Nothing was checked: ...` on stderr and exits `3`, and the line names the filters in use (`-v`, a pattern, a `-D` pattern, `-M`, `-F`, `-A`) or says that no block device is listed or shown. That covers `-v` with no pattern or one that matches every row (`-v "$SKIP"` with SKIP empty, `-v '.*'`, `-v .`: NAME is never blank), a pattern that matches nothing on this host (a typo, `-D nvme` where there is no NVMe, a disk that is gone), `-M` with nothing mounted, `-A` with every device idle, and a host whose `/sys/class/block` lists no device or cannot be read; `-P` adds the mounts of pseudo and network filesystems to the table, so each of them is a row to judge, except a mount with zero blocks (`/proc`, `/sys`, cgroups), which stays hidden unless `--show_zero_size_devices` (one that another mount covers is shown: its size is not asked for). A ZFS dataset is one of these: a host with `/` on ZFS needs `--check -P` to have its space judged. For a check of space and inodes only use `-x SMART` (it can pass a filesystem whose disk has left the system, an array, an LVM RAID or a btrfs that is `DEGRADED`, and an ext4 with `FS ERRORS`: only `SMART` says so); to skip a disk that has no SMART (an SD card, a USB stick) filter it out, e.g. `statblk --check -D -v mmcblk`. `FSUSE%`, `SMART` and `IUSE%` are always added to the shown columns (`IUSE%` to the default ones only where it is why) so you can see why a row failed; excluding one with `-x` turns that check off (`-x FSUSE` that of the inodes too, unless `-o` names `IUSE`; in a crontab `%` needs a backslash), and excluding both `FSUSE%` and `SMART` leaves nothing to check (exit `3`). Filters (`-A`, `-B`, `-F`, `-M`, `-v` and patterns) and JSON output (`-j` / `-J`) work as usual, but filters narrow what is checked: `-M` skips disks with no mount of their own (md/LVM/ZFS/Ceph members, extra btrfs pool devices), a pattern skips a disk none of whose rows it matches (`-v`: a disk all of whose rows it matches), `-F` skips a disk with no filesystem type (the Mac's own SSD, say), `-A` skips a device with no read or write activity since boot, so a disk none of whose rows is active goes unjudged, and `-B` checks each device's `FSUSE%` at one mount point only, so cluster sweeps should run plain `--check`. A whole disk that reports a size of zero and has no partition row to show is hidden, and so not checked, unless `--show_zero_size_devices` (a known limitation, [docs/limitations.md](docs/limitations.md); when it is the only device the run exits `3`). A row is judged by its values: one whose `FSUSE%` and `SMART` are both blank (an unmounted loop, zram or device-mapper device, which has no SMART), or `N/A` and blank (an image that was made full, a covered filesystem on a volume), is not, so a table where no row holds a value (a host or a filter that leaves only such rows, `-x SMART` with nothing mounted) says `Nothing was checked: no row holds a value in FSUSE%, SMART or IUSE%.` (with `-x`, the columns left) and exits `3`; a row with a value beside them (a disk's `SMART`, a mount's `FSUSE%`) is judged as before. A check can still pass an LVM RAID one of whose disks failed while the volume was in use and is still in the system ([docs/limitations.md](docs/limitations.md)). `--check` can't be combined with watch mode.

In every mode, Ctrl-C exits `130`, and when the reader closes the pipe before statblk has written everything (`statblk -w 2 | head`) the run ends quietly with `141` (128 + SIGPIPE).

```bash
statblk --check || mail -s "disk alert on $(hostname)" ops@example.com   # cron
statblk --check -x SMART --max_use 80                                    # space and inodes only
mssh 'nodes[1-64]' 'statblk --check'                                     # whole cluster via multiSSH3
```

## Platform notes

### Linux

Uses sysfs, `/proc/self/mountinfo`, `lsblk`, and optionally `smartctl`.

- **SMART** requires `smartctl` (smartmontools). Use `--sudo` if permission is denied. It only runs against hardware-backed disks (not loop, dm, md, zram, nbd, nor a CD or DVD drive). smartctl runs with `-n standby`, so spun-down drives are not woken (not even by watch mode); they show `STANDBY` until they're next awake (also for a SAS disk's `STANDBY BY TIMER`, `STANDBY BY COMMAND` or `LOW POWER`). This is verified for SATA drives on the kernel's libata driver; drives behind USB enclosures or some RAID/SAS controllers may still spin up, because smartctl's device-type probe goes through the bridge. On a hardware disk where SMART can't be read the column says why (`NO SMARTCTL`, `DENIED`, `UNKNOWN`; `UNKNOWN` also for a disk that `/sys` lists but that has no `/dev` node, as in a container that sees the host's `/sys`); it is blank for virtual devices. smartctl starts only for the disks of the rows that the filters known before the starts keep, and each row waits for its disk's; a row a later filter drops was read first (the filters: [Upgrading to 1.72](#upgrading-to-172-from-171)). A smartctl stuck in uninterruptible I/O on a dying disk can't be killed and outlives the refresh (and statblk); while one (a process of root's or of your own named `smartctl`, or `smartctl.*` as a wrapper or a diversion runs it) older than `--timeout` (60 s with `--timeout 0`) is still running on a disk, from an earlier refresh, run, cron or another tool, under `--sudo` too, statblk starts no new one and shows `TIMEOUT` for that disk at once, so `-w` leaves one per disk (two under `--sudo` when refreshes come faster than sudo starts smartctl), and separate runs within `--timeout` of a stuck smartctl each start one: it counts once older than that. A second one can also start beside a stuck one that started late and was stopped at the refresh's deadline, in a library call at `-t 0` within 60 s of one that left it (the call then waits for it with no limit), and where the `/proc` scan runs out of file descriptors; on macOS, which has no `/proc`, every refresh starts another beside a stuck one; and at `-t 0` another healthy smartctl of root's or your own older than 60 s makes its disk read `TIMEOUT`, so `--check` exits 1 ([docs/limitations.md](docs/limitations.md#a-disk-with-a-stuck-smartctl-that-statblk-cannot-find-gets-another-beside-it)). It sees only processes in statblk's own `/proc`: with `hidepid` as a non-root user (`--sudo`), or in a fresh container, it can't see an earlier stuck smartctl, so run statblk as root on the host, or in hidepid's `gid=` group ([docs/limitations.md](docs/limitations.md)).
- **A mount belongs to the device of its number** (the major:minor in `/proc/self/mountinfo`, through `/sys/dev/block`), whatever its source is called (`/dev/root`, a `/dev/mapper` name that a container lacks); btrfs, whose number is no disk's, to the device its source names, or, where that name is no device's, to the one btrfs in `/sys/fs/btrfs` that no other mount names. A FUSE mount that names a device belongs to it where root or you made the mount; another user's is one of `-P`'s rows (`fuse.sshfs#/dev/sdb1`).
- **A disk that is gone has a row.** A filesystem whose disk has left the system while it was mounted (a dead NVMe controller, a drive its HBA dropped) keeps its row, with `SMART` `UNKNOWN` (`FS ERRORS` for an ext4 whose count of errors is above 0): its `FSUSE%` is only what the kernel remembers. So does an LVM, LUKS or RAID device that holds such a disk, itself or through another device, and a multipath disk that has lost every path; and each disk that a mounted btrfs on several disks has lost has a row of its own. A redundant md array that runs without one of its disks (it failed, it was taken out, a new one is still being rebuilt; a new RAID5 until its first build ends) reads `DEGRADED`, by the kernel's own count, and so do its partitions and the volumes on it. So does an LVM RAID that was activated without one of its disks, as LVM does by default when it activates one, with what lies on it and the parts of it that stand for that disk, until the disk is back and `lvchange --refresh` has taken it in, or `lvconvert --repair` has put another in its place. So does a btrfs that was mounted without one of its devices (`-o degraded`; Linux 5.6 and later tell), unless the disk of its row says something worse.
- **An ext4 with errors** reads `FS ERRORS` (ext2 and ext3 too, where the ext4 driver mounts them): the kernel has found an error in it since its last `e2fsck`, by its own count (`/sys/fs/ext4/<device>/errors_count`), and may have stopped writing to it. While it is mounted that stays so, also when it is mounted again and takes writes (not where the disk took no write any more, so that the count was not kept), until a whole `e2fsck -f` while it is not mounted (for `/`, at a boot that checks it). `DEGRADED`, `FAILED!` and `TIMEOUT` are shown in its place, and it in the place of `UNKNOWN`. `dmesg` says what was found. An XFS that shut itself down while its disk is still there has `FSUSE%` `ERROR`; of a btrfs's errors [statbtrfs](https://github.com/yufei-pan/statbtrfs) tells.
- **squashfs on loop devices** (snap packages, AppImages) is hidden by default: these images are read-only, made full and never written again. Use `--show_squashfs` to list them. Other loop devices, such as a mounted disk image, are always shown.
- **autofs** trigger mounts are ignored (stat-ing them would trigger the automount); the real filesystem appears once mounted.
- **READ / WRITE** come from `/sys/class/block/*/stat` (always 512-byte sector units): a since-boot average on the first query, live rates on later watch refreshes (see [READ / WRITE numbers](#read--write-numbers)).

### macOS

Uses `diskutil` and `mount`, found in `/usr/sbin` and `/sbin` too when `PATH` lacks them (cron's does). READ and WRITE are blank (`null` in `-J`): macOS has no per-device throughput to read, so `-A` filters nothing. APFS snapshot nodes such as the sealed system volume (`disk3s1s1` on `/`) are listed. Every device is listed, mounted or not, except one whose size reads 0 (shown with `--show_zero_size_devices`). `DISCARD` is `diskutil`'s `Solid State`. A mounted volume's `SIZE` and `FSUSE%` are what `statfs` says, whose total and free space `df` shows too, also for a volume of 2^32 blocks or more (16 TiB at 4 KiB a block), of which `statvfs` counts only a part before Python 3.13. `smartctl` runs once `diskutil` has answered, on one disk after the other: `disk0` and the APFS containers on it are one SSD, which takes one at a time (so a disk whose turn does not come within `--timeout`, behind a stuck or slow one, reads `UNKNOWN`).

## Upgrading to 1.76 from 1.75

- **On macOS** a mounted disk image (`.dmg`) has a blank `SMART`, as it has none to read. With `smartctl` installed it read `UNKNOWN`, and `--check` exited 3 while one was mounted. `diskutil`, which tells an image from a disk, now runs for `SMART` alone too.
- **On macOS** a healthy SSD read `UNKNOWN` in about one run of twenty, and `--check` exited 3: `smartctl` could not open it while `diskutil` started beside it. It runs after `diskutil` now, so where `diskutil` hangs, a run takes up to one `--timeout` longer.
- The embedded multiCMD is now 1.87. It runs whenever the installed multiCMD is older than 1.87, missing, or fails to import. With `--sudo`, on Linux with Python 3.11 or newer, a hung `smartctl` that `-t` or a Ctrl-C stops ends now where sudo may send the signal (not through sudo 1.9.9); it ran on as root on CentOS 7. sudo's log has a few more lines for it (`sudo -n timeout 9 /bin/kill ...`). One that hangs in the kernel on a dying disk still cannot be ended.

## Upgrading to 1.75 from 1.74

Run `--check` once by hand after the upgrade, before cron does: what it finds may be old.

- **`--check` exits 1 where 1.74 exited 0** (Linux):
  - a mounted ext4 in which the kernel has found an error since its last `e2fsck`, read-only since then or not (`SMART` is `FS ERRORS`, a new value). The kernel's count is on the disk, so an old error counts too. A boot clears it for a filesystem that `/etc/fstab` has checked (its last field is not 0), `e2fsck -f` for any other, while it is not mounted. Until then `-D -v '^sdb1$'` leaves that row out, with its `FSUSE%` and, for a whole disk, its `SMART` (`-x SMART` would stop the health check of every disk);
  - an LVM RAID that was activated without one of its disks, which LVM does by default when it activates one, or whose lost disk was taken out of the group (`vgreduce --removemissing`); and any LVM volume that lacks a part and was activated with `--activationmode partial` (`SMART` is `DEGRADED`).
- **Exit 1 where 1.74 exited 3** (Linux): such an ext4 whose disk has left the system, or gives no SMART.
- **No longer exit 1 or 3** (Linux): where a shared mount tree leaves two mounts side by side at one place, neither on top of the other, a path reaches the first; the second one's `FSUSE%` is `N/A` now. (Of two on top of each other it reaches the upper one, as before.) For a btrfs, or with `-P` a network or memory filesystem, it could be the first one's.
- **On macOS**, no longer exit 3 in some runs for a healthy SSD (with `smartctl` installed `disk0` or an APFS container on it read `UNKNOWN`). Exit 1 now, where 1.74 exited 0, for a sparse image of 16 TiB or more on a disk that has little room left for it: its `FSUSE%` goes by that room, as that of a smaller one always did, and not by what `diskutil` says of the image.

Also new:

- Library: `get_statvfs_use_size()` has no `whole` any more (it always counts in full), and raises `FileNotFoundError` where it raised `CoveredMount`, which is gone, as are `macos_use_size()`, `macos_whole_counts()` and `SPACE` in what `get_macos_diskutil_info()` returns; `ext4_errors()` is new.

## Upgrading to 1.74 from 1.73

`--check` answers differently. To see on which hosts, run it once by hand after the upgrade, before their cron does (`mssh 'nodes[1-64]' 'statblk --check'`):

- **Look at your cron line first.** `-x FSUSE` did nothing in 1.73, which went on checking the space; it is also all that statblk gets of a crontab's `-x FSUSE%`, as cron cuts the line at a bare `%`. 1.74 takes the name: neither space nor inodes are checked, and a full filesystem exits 0. Take it out if they should be.
- **Exit 1 where 1.73 exited 0** (Linux):
  - a filesystem that has used 90% (`--max_use`) or more of its inodes, as `df -i` counts them: at 100% it takes no new file, however much space is free. The new column `IUSE%` shows it. `-x IUSE` turns this check off (1.73 ignores that name, so a crontab can have it before the upgrade);
  - a redundant md array that runs without one of its disks, also while a new one is being rebuilt (so a new RAID5 until its first build ends: mdadm creates it that way), and, on Linux 5.6 and later (not CentOS 7), a btrfs that was mounted without one of its devices (`SMART` is `DEGRADED`). Where that is on purpose, `-D -v '^md9'` leaves the array's rows out (a volume on it needs a pattern of its own), and their `FSUSE%` with them;
  - a full btrfs whose mount names no device that is there (`/` as `/dev/root`, the host's `/dev/mapper` name in a container): 1.73 had a row for it only with `-P`. With `-P`, that row's `NAME` is now the device's (`sda2`, not `root`).
- **Exit 1 where 1.73 exited 3** (Linux): a redundant array that has marked failed a disk that left the system, and the volumes on it (`DEGRADED`).
- **Exit 3 where 1.73 exited 0** (Linux): a btrfs on several disks of which one has left the system (the lost disk has a row, with `SMART` `UNKNOWN`; 1.73 told only the disk that the mount names), and a multipath disk that has lost every path, with what lies on it.
- **No longer exit 1**: a healthy disk whose smartctl takes 2 to 30 s to answer (busy with a scrub, say), and with `-P` a mount that slow. `--check` waits up to 30 s by default now, a table 2 s as before, so a run on a host with a stuck disk or a hung mount can take that long (a monitoring agent may give up sooner); `-t 2` brings the old limit back. Nor a disk because of another user's `smartctl`: only root's and your own count (`TIMEOUT`).
- **No longer exit 3** (Linux): a CD or DVD drive, a VM's virtual one too: it has no SMART, so its cell is blank.
- **No longer exit 1 or 3** (Linux): a filesystem that another one is mounted over, or over a folder above it, reads `FSUSE%` `N/A`. 1.73 did that only for one on a disk, and only where the mount on top answered: else it read `TIMEOUT` or `ERROR`, and for a btrfs, or with `-P` a network, memory or ZFS filesystem, it could show and judge the figures of the one on top.
- **On macOS**: exit 1 for a nearly full volume of 2^32 blocks or more (16 TiB at 4 KiB a block) also where `diskutil` does not answer; no longer 1 while a full read-only disk image (an installer's `.dmg`) is mounted; no longer always 3 (`NO SMARTCTL`) under cron with Homebrew's smartctl, whose folder cron's `PATH` lacks (a Mac's own SSD can still read `UNKNOWN` in one run and `OK` in the next, until 1.75).

Also new:

- `IUSE%` is the last of the default columns: with those, each of `-j`'s rows is one longer and `-J`'s objects have one key more; `--check -o NAME` shows it after `SMART`. The default table has it only when a filesystem is at `--max_use` or above; naming it with `-o`, or `--show_empty_columns`, shows it always. A pattern is matched against it as against any column, and `Nothing was checked: ...` names it too.
- `-o` and `-x` take `FSUSE%` without its `%`. 1.73 ignored `FSUSE` (for `-o` with a line on stderr), so a script that passes it gets a column more, or one fewer.
- On a terminal too narrow for the table (also with `COLUMNS` set, as under `watch`), `NAME` and `SMART` are no longer cut below 32 characters: on 80 columns every NVMe row was `nv..`, and `FAILED!` was `FAI..`. Where the default columns do not fit even with those two whole and the rest cut to their headings, `UUID`, then `SERIAL`, then `MODEL` are left out (`-R`, or `-o` naming them, keeps them). The table can still be wider than the terminal.
- On Linux, nothing is asked at the path of a covered mount, and `-B` takes a mount point that leads to the filesystem, where there is one.
- Another user's FUSE mount that names a device is no longer listed or judged as that device's: it is one of `-P`'s rows.
- Each pattern is a regular expression of its own: `statblk nvme '(?i)SDY2'` works (Python 3.11 and later refused it), and a flag or a group's number counts in its own pattern only.
- An unmounted LVM, LUKS or multipath volume has its `FSTYPE`, `UUID` and `LABEL` also where `/dev/mapper` holds nodes and no links (no udev: some containers).
- A character that the encoding of stdout lacks is shown as `\xe9`. It ended the run in a traceback, exit 1 (an accented label, Python 3.6 under cron on EL8).
- The embedded multiCMD is now 1.86. It runs whenever the installed multiCMD is older than 1.86, missing, or fails to import. Nothing statblk shows changes.
- Library: `lost_disks()` returns a dict, `{device: 'UNKNOWN' or 'DEGRADED'}`, where it was a set of the devices; `compile_filter_pattern()` returns an object whose `search()` says yes or no; `get_drives_info()`'s default rows have `IUSE%` as their last column; `MountEntry.COVERED` is new.

## Upgrading to 1.73 from 1.72

`--check` answers differently:

- **Exit 3 where 1.72 exited 0** (Linux): a mounted filesystem whose disk has left the system, and an LVM, LUKS or RAID device that holds such a disk (`SMART` `UNKNOWN`; 1.72 had no row, or one with a blank `SMART`); a `/proc/self/mountinfo` that cannot be read (a chroot with no `/proc`); a run with nothing to judge but `N/A` (`Nothing was checked`), as with a pattern that matches only a covered mount on a volume (a partition's row still has its disk's `SMART`).
- **Exit 1 where 1.72 passed over a full filesystem**: `/` whose source is `/dev/root` (a kernel that mounts its root itself; a btrfs there still has a row only with `-P`), and in a container the bind mounts from the host's LVM or LUKS devices; with `-A`, one on an md array on an older kernel (CentOS 7's 3.10, for one), or on a partition of an NVMe disk under the kernel's own multipath (`READ` and `WRITE` are blank now, not `0 B/s`); on macOS, one of 2^32 blocks or more (16 TiB at 4 KiB a block), whose `SIZE` and `FSUSE%` now come from `diskutil`, where it answers.
- **No longer exit 1**: a mounted image that was made full (ISO 9660, read-only UDF, squashfs, erofs, cramfs), and macOS's `/dev` with `-P` (`FSUSE%` is `N/A`, not `100%`); a health that smartctl could not read (`UNKNOWN!`, an NVMe health log it may not or cannot read), which is `UNKNOWN` or `DENIED`, exit 3; a pattern that is not a valid regular expression, exit 3 (2 without `--check`); on macOS, a volume over 16 TiB that 1.72 read as nearly full while it was not.
- **No longer exit 3** (Linux): a filesystem on a disk that is hidden by a mount on a folder above it (`FSUSE%` `N/A`, not `ERROR`).

Also new:

- On Linux, a filesystem on a disk has `FSUSE%` `N/A` and no `SIZE` where another one is mounted over it, or over a folder above it. 1.72 showed, and judged, the size and use of the one on top, or read `ERROR` (for btrfs and ZFS 1.73 still does).
- A table that goes to a pipe or a file is whole, not cut to the terminal's width, unless `COLUMNS` is in the environment (as under `watch`).
- A stuck smartctl that runs under a wrapper as `smartctl.*` (a dpkg diversion's `smartctl.distrib`) is found: its disk reads `TIMEOUT` and gets no new one, where 1.72 left one more at each refresh.
- On the first query, the `READ` or `WRITE` of a device that moved bytes in 0 ms of counted time (every md array on an older kernel, such as CentOS 7's 3.10) is blank (`null` in `-J`), not `0 B/s`, and `-A` keeps it: 1.72 hid it as idle, so `--check -A` could pass over its full filesystem.
- `-P` asks the system about no mount source outside `/dev/`: 1.72 looked each one up (a relative one in the current folder), and could hang there on a server that did not answer.
- Started by a program that ignores SIGCHLD, statblk took every command that failed for one that worked: a failed `lsblk`, `mount` or `diskutil` was not named, and `--check` could exit 0 over it. It now sees the failure there too.
- The embedded multiCMD is now 1.85. It runs whenever the installed multiCMD is older than 1.85, missing, or fails to import. Nothing statblk shows changes.
- Library: `MountEntry.OPTIONS` is gone; `MountEntry.DEV` (the device number of a filesystem on a disk), `MountEntry.READ_ONLY` and `lost_disks()` are new; `unanswered` can hold `'mount': None` on Linux; `compile_filter_pattern()` exits 2 by default, not 1.

## Upgrading to 1.72 from 1.71

- `smartctl` starts only for the disks of the rows that the filters known before the starts keep. These leave a row out first: `-M`, a `-D` pattern, `-v` with no pattern (`-v .` without `-D` still starts theirs, as in 1.71) and, for a device that is not mounted, `-A` (`-w` turns it on from the second refresh, and only with no pattern; an `-A` given on the line applies before the starts with a pattern too) and, on Linux, a size of 0 (not with `--show_zero_size_devices`; on macOS sizes come after the starts). A disk with no `/dev` node here (a container that sees the host's `/sys`, even where a partition's node is) gets none. `-F` ([docs/limitations.md](docs/limitations.md#-f-still-reads-smart-for-a-disk-whose-rows-it-then-hides)), a pattern without `-D` and a mount's size 0 or idle drop a row after its SMART is read. With `--sudo`, a refresh that starts none does not sign in. 1.71 started one on every disk and stopped those no row read at each refresh's end, waiting up to 2.5 s for one that did not end; that stop, its wait and the record of stopped disks are gone.
- At `--timeout 0`, a smartctl of an earlier run or another tool older than 60 s (smartmontools' SCSI default, and the kernel's NVMe admin default) counts as stuck: its disk shows `TIMEOUT` at once and gets no new one (1.71 started another every run). What statblk starts at `-t 0` is still waited for with no limit.
- With `--sudo` and `-w` refreshes coming faster than sudo starts smartctl, a stuck disk can have two at once, as in 1.70 (1.71: one).
- On macOS, `mount` runs before the smartctl commands and before `diskutil`, as `-M` needs its answer first: when both are stopped or fail, stderr names `mount` first, and so does `get_drives_info(cut=)` (which lists only commands the timeout stopped).
- Library: `stop_smartctl()`, `find_stuck_disks()`, `STOP_SMARTCTL_WAIT`, `find_stuck_smartctl(unreadable=)` and `read_text(raise_errors=)`, which 1.71 added, are gone. `start_smartctl(block_devices, timeout)` is 1.71's (a device whose disk has no `/dev` node here now gets none); `get_drives_info()` starts disks with the new `start_smartctl_on(disks, timeout)`, and `hidden_before_smart()` says which rows are dropped before the starts.

## Upgrading to 1.71 from 1.70

- Every refresh stops at its end each `smartctl` it started that still runs, not only one still waiting to start, and waits up to 2.5 s for it to end, so in watch mode the next refresh no longer starts a second one beside it on a disk none of whose rows is shown (`-M`, a `-D` pattern). 1.70 left them running: with `-w 1 -t 3 -M` and a smartctl that hangs, 3 ran on a disk at once, and at `-t 0` one more every refresh. A smartctl that cannot be killed (a dying disk) is found at the next refresh, under `--sudo` too, and its disk gets no new one and reads `TIMEOUT`, at `--timeout 0` and at any `--timeout`, while any smartctl runs on a disk it stopped one on (whoever started it); at `--timeout 0` the disk reads it only where an earlier refresh did not show its row, as a shown disk's row waits for its smartctl with no limit (1.70 the same). 1.70 started another beside it (at `-t 0` on such a disk every refresh, and with `-w` shorter than `--timeout`, `--timeout` divided by `-w` of them).

## Upgrading to 1.70 from 1.69

- Every refresh, `-t 0` too, stops at its end each `smartctl` still waiting to start (more disks than the open-file limit lets run at once, and a disk none of whose rows is shown: `-M`, a `-D` pattern), so in watch mode it never starts beside the next refresh's own on that disk. 1.69 did that only with a `--timeout`.

## Upgrading to 1.69 from 1.68

- The embedded multiCMD is now 1.83. With more disks than the open-file limit lets smartctl run for at once (about 200 at the usual `ulimit -n` of 1,024), 1.68 read `UNKNOWN` for the rest (`--check` exited 3); now each runs as others end, and one that started late gets its own `--timeout` from its start (a refresh can run one more `--timeout` past its deadline, only where starts came late). One still waiting to start when the refresh's deadline comes reads `UNKNOWN` (`--check` exits 3; for many disks raise `-t` or `ulimit -n`); one that ran its `--timeout` without answering reads `TIMEOUT` (exit 1), as a stuck smartctl does, whether multiCMD stopped it or it was still running. On a glibc Python before 3.14 without `_ctypes` multiCMD's starts do not wait (its own limit, since 1.81), so there a disk past the limit reads `UNKNOWN`, as in 1.68.

## Upgrading to 1.68 from 1.67

- `--sudo` runs only `smartctl` under sudo, every disk's in one call, so a run signs in once (one `sudo -v`), where 1.67 signed in for `lsblk` and for each disk (on macOS also for `diskutil` and `mount`). With a password sudo and no terminal (cron, `ssh` without `-t`) SMART is still not read, but the run ends sooner and, on most sudo versions, counts fewer failed logins than 1.67, which could lock the account at pam_faillock's `deny=3` in one run. For cron use root or a user whose sudo rules are all NOPASSWD: a NOPASSWD rule for `smartctl` beside a password rule reads SMART, but `sudo -v` still fails, so sudo's refusal is printed on every run and may count as a failed login. A run with no SMART to read (`-x SMART`, no hardware disk) runs no sudo at all.
- `--timeout` counts from once sudo has signed in, so a slow sign-in no longer leaves `smartctl` and `lsblk` no time (1.67 showed `TIMEOUT`).
- `lsblk` (and on macOS `diskutil` and `mount`) run as you with `--sudo`. They read what any user can (udev's records, which an `lsblk` built with libudev takes for every device sysfs lists: EL, Ubuntu and Debian's are). An `lsblk` built without libudev (Alpine's) leaves an unmounted filesystem's `FSTYPE` blank (`UUID` and `LABEL` too where /dev/disk has no links) where 1.67's `sudo lsblk` read them from the disk, and `-F` then hides it: run statblk as root there.
- The embedded multiCMD is now 1.75, and with it how `smartctl` runs under sudo on a terminal: as `sudo -n`, after a `sudo -v` that asks for the password in the foreground. `statblk --sudo &` with nothing remembered asks nothing and reads no SMART (`UNKNOWN` or `TIMEOUT`), where 1.67 stopped the job. A sudo that signs in with no question (an ssh agent, Kerberos) can be refused where it remembers nothing (in a background job, or on a terminal with `timestamp_timeout=0`; not on sudo 1.9.9), where 1.67 read SMART; give `smartctl` a NOPASSWD rule, or for a background job run statblk in the foreground. What sudo 1.9.9 counts as a failed login is in [docs/limitations.md](docs/limitations.md).

## Upgrading to 1.67 from 1.66

- A spun-down SCSI/SAS disk reads `STANDBY` in `SMART`, and counts as healthy in `--check`, for each low-power answer smartctl gives under `-n standby` (`STANDBY BY TIMER`, `STANDBY BY COMMAND`, `STANDBY_Y BY TIMER`, `STANDBY_Y BY COMMAND`, `LOW POWER`). 1.66 showed `UNKNOWN`, so `--check` exited 3.
- A hardware disk that `/sys` lists but that has no `/dev` node here (a container that sees the host's `/sys` but none of its device nodes, Docker's default) reads `UNKNOWN` in `SMART`, as do its partitions, so `--check` lists them and exits 3. 1.66 left them blank, which counted as healthy: with `-P`, or a bind mount that gave a disk an `FSUSE%` row, the run exited 0 though no disk's SMART was read. A container that checks only its own space runs `statblk --check -x SMART` (with `-P` for its overlay root); one given a disk's node and the rights smartctl needs (`--device /dev/sda --cap-add SYS_RAWIO` for SATA, `--cap-add SYS_ADMIN` for NVMe) reads that disk's SMART, for its partitions too, which 1.66 left blank (`--check -M` did not judge the disk).

## Upgrading to 1.66 from 1.65

- `-D` also matches the name `NAME` shows, not only the device path: `-D '^sda$'` now finds the disk (1.65 searched `/dev/sda` only, so it found nothing and `--check` exited 3), `-D '^pve-root$'` the device-mapper device. Every pattern that matched in 1.65 still matches; a `-D -v` pattern can now drop a row that 1.65 kept: `-D -v '^s'` kept every row (no path starts with `s`) and now leaves out `sda` and its partitions. Under `--check` a row left out is not judged: such a run can exit 0 where 1.65 reported that disk.
- `--check` exits 3, with `Nothing was checked: no row holds a value in FSUSE% or SMART.` (with `-x`, the one column left) on stderr, when the table has rows but none holds a value in a checked column: a host, or a filter, that leaves only unmounted loop, zram or device-mapper devices, or `-x SMART` with nothing mounted. 1.65 exited 0. A row with a value beside them (a disk's `SMART`, a mount's `FSUSE%`) is judged as before. A container lists the host's block devices but, without their `/dev` nodes, reads no SMART (from 1.67 it shows `UNKNOWN`); to judge its own mounts, add `-x SMART -P`.

## Upgrading to 1.65 from 1.64

- `--check` exits 3, with a line on stderr (`Nothing was checked: ...`), when it is left nothing to judge: `-x` leaves out both `FSUSE%` and `SMART` (whatever `-o` names), or the table has no row left after the filters (`-v` with no pattern or one that matches every row, such as `''`, `.*`, `.` or `.+`, since NAME is never blank; `-M` with nothing mounted; `-A` with every device idle), or no block device is listed or shown (`/sys/class/block` empty or not readable, or only a whole disk of size zero; `-P` adds the mounts of pseudo and network filesystems that have blocks to the table, so each is judged). 1.64 exited 0 without saying that nothing was checked. A pattern that matches nothing on this host (a typo, a disk that is gone) now exits 3 too: 1.64 exited 0. `-j` and `-J` print what they print for a healthy run (`-j` the header row, `-J` `[]`; `[]` for `-j` too when `-x` and `-o` leave no valid column).
- In watch mode, READ or WRITE is blank (`null` in `-J`) for one refresh after the device's counter went back (the device was removed and added again under its name, or the counter wrapped), where 1.64 showed a negative rate (`-J` already gave `null`). A device that `/sys/class/block` stops listing for one refresh shows its since-boot average again when it returns, as in 1.64.
- `statblk -w 2 2>>log` on a terminal writes a command's note (stopped, not found or failed) to the log once per run, where 1.64 wrote it on every refresh. With stderr on the terminal too, the note still follows each redrawn table.
- `-o ALL` (any case) is read as `-o all`; 1.64 read it as an unknown column and printed an empty table.
- The embedded multiCMD is now 1.70. Nothing statblk shows changes.
- Library callers: `get_read_write_rate_throughput_iter()` yields None for a direction whose counter went back.

## Upgrading to 1.64 from 1.63

- A command that is not found or fails is now named on stderr, with what it leaves missing, and counts in `--check` as one `--timeout` stopped does (1.63 counted only a stop): `lsblk` on Linux, `diskutil` and `mount` on macOS. A healthy `--check` that 1.63 passed with exit 0 can now exit 3: on macOS when `mount` fails (FSUSE% was not read), and with a pattern (not `-D`) when `lsblk` or `diskutil` is missing or fails. With `--sudo`, a missing `lsblk` reads `lsblk failed (exit 1)`, sudo's own status. The "lsblk not found" note now also shows with `-F` and when no row is left.
- macOS: `diskutil` and `mount` are also looked up in `/usr/sbin` and `/sbin`, which cron's `PATH` (`/usr/bin:/bin`) lacks. Under cron, 1.63 found neither: no SIZE, FSTYPE, UUID or LABEL from `diskutil`, no mounted filesystem, and `--check` read no FSUSE%.
- macOS: FSTYPE is the word `mount` prints (`apfs`, `msdos`, `exfat`, `hfs`) for unmounted volumes too, where 1.63 showed `diskutil`'s `APFS` or `MS-DOS FAT32`, so a pattern matches mounted and unmounted volumes alike. READ and WRITE are blank (`null` in `-J`), not a `0 B/s` statblk never measured, so the default table hides them.
- `-F`, `-A` and the size filters no longer drop a row on a value statblk could not read: on Linux a sysfs size or stat that cannot be read (a device that vanished mid-run) leaves SIZE, or READ and WRITE, blank (`null` in `-J`). `-A` keeps the `-P` rows on Linux, and `-A` (so watch mode after its first refresh) keeps a mount whose FSUSE% is `ERROR` or `TIMEOUT`. A failing disk 1.63 hid this way is reported by `--check` (exit 1).
- On Linux a hidden NVMe multipath path node (`nvme3c3n1`: no device number, no `/dev` node, and its namespace `nvme3n1` is the same disk) is no longer a row, as `lsblk` does not list it.
- Mount points: on macOS a `-P` share whose source has a space is listed, and a volume whose mount point holds " (" gets its FSUSE% (1.63: `ERROR`, so `--check` exited 3); on Linux so does a mount point that is not UTF-8, or not ASCII under Python 3.6 in the C locale (EL8's). An SMB or CIFS source shows as `//server/share` (1.63: `/server/share`).
- The embedded multiCMD is now 1.68. On a terminal that reports no size (0 columns: `script` with no terminal of its own, some CI runners) the table fits 80 columns, or `COLUMNS`; 1.63 cut every column to its heading's width there. Through a pipe nothing changes.
- Library callers: `get_drives_info()` takes `unanswered=`, a dict that gets each command that did not answer in full with its return code (124 stopped, 127 not found, other failed); `cut=` still gets the stopped ones. `parseMount()` takes `unanswered=` in place of `cut=`, `get_macos_diskutil_info()` in place of `cut=` and `failed=`, `find_smartctl()` is `find_command(name)`, `SMARTCTL_FALLBACK_DIRS` is `SBIN_DIRS`, and `LSBLK_MISSING_NOTE` is gone.

## Upgrading to 1.63 from 1.62

- macOS: every device is listed, mounted or not (except one whose size reads 0), with the SIZE and FSTYPE of an unmounted device, and the UUID, LABEL and DISCARD, from `diskutil`. On macOS 26, 1.62 read only the first of the sections `diskutil info -all` prints for each device, so a disk with no mounted filesystem (such as the internal SSD's `disk0`) was not listed, and `--check` did not see its SMART. `--check` now judges it: one whose SMART cannot be read (an unmounted USB disk, a disk image) exits 3 where 1.62 did not list it.
- A row is no longer dropped on a value statblk could not read (not run, stopped or failed), except `-M` with a stopped `mount` (the disks it did not list go, and stderr says so) and the cases in [docs/limitations.md](docs/limitations.md), where a source that failed without being stopped, or a size that reads 0, still hides a row. On macOS a device `diskutil` gave no size is listed with SIZE blank (a size of 0 still hides it), and `-A` filters nothing (1.62 listed no device). `-F` keeps a device whose filesystem type could not be read (no `lsblk`, a stopped or failed `lsblk` or `diskutil`, a stopped `mount`), with FSTYPE blank. A mount whose `statvfs` fails (`EIO`, a directory you cannot search) is listed with SIZE blank and FSUSE% `ERROR` (`-J`: `null`), where 1.62 dropped it as a size of 0.
- `--check` exit codes: a failing disk 1.62 hid that way is reported (exit 1, where 1.62 gave 0 or 3). A mount with FSUSE% `ERROR` exits 3, or 1 when its disk's SMART fails. A stopped `diskutil`, or a stopped `lsblk` with `-F`, no longer turns a healthy run unknown: it exits 0 and prints nothing, where 1.62 exited 3. A stopped `mount` on macOS, and any stopped command with a pattern (not `-D`), still count as before.
- On macOS the LABEL and UUID, and the FSTYPE of an unmounted device, now come from `diskutil`, so a pattern matches more text than in 1.62: it can keep rows 1.62 dropped, and `-v` can drop rows 1.62 kept.
- The stderr notes for a stopped `diskutil` and for a missing or stopped `lsblk` say what is left blank.

## Upgrading to 1.62 from 1.61

- The embedded multiCMD is now 1.67. It runs whenever the installed multiCMD is older than 1.67, missing, or fails to import. Nothing statblk shows changes.
- A command `--timeout` stopped is now named on stderr, after the table or JSON and once per run in `-w` (under each table when it is redrawn on a terminal): `lsblk` (Linux, when FSTYPE, UUID, MODEL or SERIAL is shown, or `-F` needs FSTYPE), `diskutil` or `mount` (macOS), with what it leaves missing. 1.61 said nothing. In `--check`, one that can hide what the check reads makes a run with no problem exit 3, where 1.61 exited 0 ([Health check](#health-check) says which); a healthy run exits and prints as in 1.61, and a run that exits 1 or 3 also names each stopped command.
- On Python 3.6 (EL7, EL8), a Ctrl-C that landed just as statblk started a filesystem's statvfs thread could hang `statblk -w` for good. It now exits 130.
- pip no longer installs multiCMD for statblk. With pip 9 (EL7, EL8) and multiCMD 1.57 or older installed, `pip3 install -U statblk` stopped with `configparser.DuplicateOptionError`. A multiCMD installed only for statblk can stay or go.

## Upgrading to 1.61 from 1.60

- On macOS, `-t 0` now gives `diskutil` and `mount` no limit, as it already did for `smartctl` and `statvfs`. Before, `diskutil` got 4 s and `mount` 1 s, so a slow one left SIZE, FSTYPE, MOUNTPOINT and other columns blank.
- On macOS, a non-zero `-t` now limits `mount` too. It gets `--timeout` (2 s by default), where it always got 1 s. `diskutil` gets `--timeout`, as before. Both limits count time without output.
- Library callers: `get_drives_info()` with no `timeout` now waits without limit for every command. In 1.60 it printed a `TypeError` traceback and left the lsblk columns blank on Linux, and on macOS gave `diskutil` 4 s and `mount` 1 s.
- The embedded multiCMD is now 1.61. It runs whenever the installed multiCMD is older than 1.61, so multiCMD itself need not be upgraded.
- On Python 3.6 to 3.10, a Ctrl-C that stops a command just as it starts no longer crashes the Python that starts it. On 3.6 and 3.7 that crash left a core dump, which abrt or systemd-coredump then reported.
- On Python 3.6 to 3.10, a Ctrl-C while `diskutil` or `mount` starts on macOS no longer leaves that command running after statblk ends.
- A first Ctrl-C that lands in the few milliseconds when statblk starts `lsblk` or `smartctl` is now dropped a little more often (about 1 in 700 of those, against 1 in 1,400). Python prints "Exception ignored". Press Ctrl-C again.

## Upgrading to 1.60 from 1.59

- `-t 0` now waits for `lsblk` with no limit, as it already did for `smartctl`. Before, it did not wait at all, so a slow `lsblk` could leave SERIAL and other `lsblk` columns blank. With a limit, `lsblk` now gets what is left of the refresh's `--timeout`, not a fresh `--timeout` of its own.
- The embedded multiCMD is now 1.58: no change to how commands run. The embedded copy also runs when the installed multiCMD fails to import in any way, not only when it is older or missing. multiCMD itself need not be upgraded.

## Upgrading to 1.59 from 1.58

- The embedded multiCMD is now 1.57. It runs whenever the installed multiCMD is older, so multiCMD itself need not be upgraded.
- Faster command starts on Python 3.6 - 3.10, where the embedded multiCMD 1.57 imports only built-in modules in the wrapper that puts each command in its own process group (about 7 ms to 3.5 ms of CPU per command on Python 3.6.8). Nothing else about starting a command changes.

## Upgrading to 1.58 from 1.57

- On Linux, a disk whose earlier smartctl is still stuck (older than `--timeout`, from a previous refresh, run, cron job or another tool) now shows `TIMEOUT` at once and gets no new smartctl. `statblk -w` leaves at most one stuck smartctl per disk instead of one per refresh (a few for a disk hidden by `-M` or a `-D` filter, which statblk never waits on), and the refresh no longer waits out `--timeout` for that disk. Separate runs within `--timeout` of a stuck smartctl each start one of their own: it counts once older than `--timeout`. macOS and `--timeout 0` are unchanged.

## Upgrading to 1.57 from 1.56

- multiCMD 1.56 or newer is required (the embedded copy is 1.56).
- With no `lsblk` installed, the "lsblk not found" note now goes to stderr after the table, not before it: once per run, and under every table while `-w` redraws a terminal, so it no longer vanishes at once. It also shows with `--sudo` now.
- A reader that closes the pipe early (`statblk | head`) now ends the run with exit status 141 (128 + SIGPIPE), not 1, so it can't be mistaken for `--check`'s "problem".
- `--debug` no longer prints the "smartctl not found" hint; the SMART column already says `NO SMARTCTL`.
- Library callers: `get_drives_info` no longer prints the lsblk note, and `cache_decorator`, `clear_caches` and `debug_msg` are gone.

## Development

Install test deps:

```bash
pip install -r requirements-dev.txt
```

Run unit tests (default; live excluded) and embedded doctests:

```bash
pytest
python -m doctest statblk.py -v
python statblk.py --doctest
```

Optional live checks:

```bash
pytest -m live          # soft smoke on this host
pytest -m live_strict   # compare FSUSE% and names to df/lsblk
```

## License

GPLv3+ — Yufei Pan ([pan@zopyr.us](mailto:pan@zopyr.us))

Project home: [github.com/yufei-pan/statblk](https://github.com/yufei-pan/statblk)
