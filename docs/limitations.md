# Limitations

Approved known limitations and deferrals. Reviewers: read this first, and don't raise these again.

### A disk with a stuck smartctl that statblk cannot find gets another beside it
- Kind: known limitation
- What the operator sees: on a dying disk a smartctl can hang where nothing can kill it. statblk starts no new one on a
  disk where one older than `--timeout` (60 s at `--timeout 0`) still runs, and shows `TIMEOUT`, but it finds that one
  only in its own `/proc`, among root's processes and your own:
  - Every refresh or run whose smartctl gets stuck leaves one more: under a `/proc` mounted with `hidepid` (common on
    shared nodes) as a user who is not root (`statblk --sudo -w`, a cron's `statblk --sudo --check`), as smartctl runs
    as root; in a fresh container with its own process namespace; and on macOS, which has no `/proc` (there also beside
    one that keeps printing, which `--timeout` never stops: it counts from the last output).
  - A second one now and then: `-w` refreshes under `--sudo` that come faster than sudo starts smartctl; a smartctl that
    started late under the open-file limit and was stopped younger than `--timeout`; a `/proc` scan that ran out of file
    descriptors; a library caller's call at `-t 0` within 60 s of one that left a stuck one (it starts another, and waits
    for that one with no limit); a stuck smartctl that another user runs without `sudo`, which from 1.74 on does not count, so
    each further user who runs statblk may add one more, once.
  - The other way round: at `-t 0`, another healthy smartctl of root's or your own older than 60 s makes its disk read
    `TIMEOUT`, so `--check` exits 1, where 1.70 and 1.71 read the disk's own answer (with a limit, one older than `-t` has
    done so since 1.58: 2 s by default, 30 s under `--check` from 1.74 on).
- The way out on Linux, for `hidepid` and containers: run statblk as root on the host, or (`hidepid`) as a user in the
  group that its `gid=` names.
- Why: nothing makes `/proc` show what the kernel hides. A record of the smartctls that a refresh could not end (1.71) kept
  the narrow cases to one, but three reviews found faults in it, and 1.72 took it out. At `-t 0` nothing else tells a
  stuck smartctl from a slow one: 60 s is smartmontools' limit for a SCSI command and the kernel's for an NVMe admin one.
- Revisit when: someone runs statblk where `/proc` hides the stuck one on a host with a dying disk, an operator reports a
  disk with two stuck smartctl, or a healthy disk reads `TIMEOUT` at `-t 0`.
- Approved: 2026-10-29, the user chose "Known limitation (Recommended)" (`hidepid` and containers). The rest: chief's
  decisions C805 (option (A), a known limitation with one README clause) and C809 (C805 stands on the corrected basis, the
  `-t 0` case being worse than 1.70 too, with its own Why and Revisit line, said plainly where `-t 0` is described),
  2026-12-15 (not the user's words; the user may reverse them, and was to be told, as they
  touch the release gate of 2026-11-09). Undo: "bring back a record of the disks whose smartctl a refresh could not end", or
  "take the 60-second age rule at -t 0 out of statblk again". Joined from two entries in 1.73; that every refresh on macOS leaves one
  more: C1347, 2026-12-25, a chief's decision too. Undo: "statblk must not leave a stuck smartctl behind on macOS". Another
  user's stuck smartctl (1.74): C1598, 2026-12-27, a chief's decision too. Undo: "count every user's smartctl again".

### `--check` does not judge a whole disk whose size reads zero
- Kind: known limitation
- What the operator sees: statblk hides a device whose size reads 0 (an empty card-reader slot, empty virtual media) unless `--show_zero_size_devices`. A partition row carries its parent's SMART, so a failing disk is still judged through any partition row that is shown; a whole disk of size 0 with no partition row shown goes unjudged by a plain `statblk --check` (exit 0, nothing printed; when it is the only block device the table has no row left, and the run exits 3 with `Nothing was checked: no block device is listed or shown`, and from 1.66 also when no other row holds a value, with `no row holds a value in FSUSE% or SMART`, from 1.74 `... in FSUSE%, SMART or IUSE%`). `statblk --check --show_zero_size_devices` judges it.
- Why: the zero-size rule keeps an empty slot from showing as a disk, and `--check` judges the rows the table shows. Reproduced with fake commands only, not on a real disk; 1.62 and 1.61 did the same. sysfs's `removable` does not tell a dead disk from a healthy device (looked at for 1.73, from source, not run): `removable` 0 with a size of 0 is also a standby path of a multipath disk (a storage array need not answer READ CAPACITY there: multipath-tools takes such paths as valid, by its commit "multipathd: accept zero-size paths in ev_add_path()"), an array's placeholder LUN (EMC's `LUNZ`), and a disk with a sector size the kernel does not take (`sd_read_capacity`). smartctl says "device is NOT READY" of a standby path, so there it would read `UNKNOWN`, and every nightly `--check` of a healthy host would exit 3.
- Revisit when: someone sees it on a real disk, or measures what smartctl answers for one.
- Approved: 2026-11-16, chief's decision C78 (the user's desk session; not the user's words): option (1), a known limitation with one README line.

### `--sudo` where sudo cannot ask, and an `lsblk` built without libudev
- Kind: known limitation
- What the operator sees:
  - On a terminal, a sudo that signs in with no question (an ssh agent, Kerberos) and remembers nothing (a background
    job, or `timestamp_timeout=0`) refuses `smartctl` (sudo 1.9.9 aside): SMART reads `UNKNOWN` and `--check` exits 3,
    where 1.67 read it (multiCMD's known limitation C311, in its docs/limitations.md).
  - On sudo 1.9.9 (Ubuntu 22.04) each refused `sudo -n smartctl` counts as a failed login (multiCMD's C312). With
    three disks, `statblk --sudo &` with nothing remembered, a run with no terminal and a password sudo, or one where
    `sudo -v` asks nothing but `smartctl` needs a password (`verifypw=any`, NOPASSWD rules that leave `smartctl`
    out) leaves 3 records and locks the account at pam_faillock's `deny=3`; SMART reads `TIMEOUT` or
    `UNKNOWN` and `--check` exits 1 or 3. 1.67 left 3 records in the no-terminal case too, and stopped the background job
    with 1 record.
  - `-w` with no terminal and a password sudo signs in once each refresh that starts a smartctl, and each failed
    sign-in counts as a failed login: the account locks at `deny=3` after three refreshes (one on sudo 1.9.9). 1.67
    counted no fewer.
  - With no terminal, a password rule beside a NOPASSWD rule for `smartctl` reads SMART, but `sudo -v` fails: sudo's
    refusal is printed on every run (cron mails it), and sudo 1.9.9 and 1.9.16 count one failed login a run (1.8.23
    and 1.9.5: none).
  - An `lsblk` built without libudev (Alpine's) runs as you under `--sudo`, so an unmounted filesystem's `FSTYPE`
    reads blank (`UUID` and `LABEL` too where /dev/disk has no links) and `-F` hides it, where 1.67's `sudo lsblk`
    read them from the disk. EL 7 to 9, Ubuntu and Debian link libudev, which answers from udev's records whoever runs
    `lsblk`.
- Why: statblk takes its sudo from the embedded multiCMD (1.75 and later), which signs in with `sudo -v` and then, on a terminal
  or where `sudo -v` failed, runs each command as `sudo -n`; telling "would ask" from "would not" takes running sudo
  without `-n`, which hangs where nobody can answer, and `-n` is what sudo 1.9.9 counts (C311, C312). A refresh that
  starts a smartctl signs in once, so `-w` does once a refresh.
  `lsblk` runs as you because `sudo lsblk` was refused where sudo cannot ask, and with libudev reads nothing more as
  root. The `lsblk` case is from util-linux's source and `ldd`, not run on a real disk.
- Workaround: root, or a user whose sudo rules are all NOPASSWD, for cron and `-w`; `sudo -v` in the foreground before
  a background run; `sudo statblk` (or root) where `lsblk` has no libudev.
- Revisit when: someone hits one of them, or multiCMD changes C311 or C312.
- Approved: chief's decision, 2026-11-30 (C325), not the user's words: one entry citing multiCMD's C311 and C312, with
  `-w` and lsblk without libudev folded in.

### `-F` still reads SMART for a disk whose rows it then hides
- Kind: known limitation
- What the operator sees: with `-F` (formatted only), a disk with no filesystem on it still gets its smartctl at each
  refresh, and the refresh waits for it; under `--sudo`, a run whose only SMART disks are unformatted signs in and shows
  only the header or the formatted rows. 1.70 and 1.71 the same; 1.72 decides `-M`, a `-D` pattern, `-v` with no
  pattern, a size of 0 (on Linux; macOS sizes come after the starts) and `-A` for an unmounted device before the starts.
- Why: deciding `-F` before the starts means waiting for lsblk's answer first, a serial wait in every refresh (0.00 to
  0.01 s measured on a Linux test host, 0.02 to 0.14 s on one with some 40 disks), and a hung lsblk would make each
  refresh up to one `--timeout` longer (at `-t 0` it would keep every smartctl from starting).
- Revisit when: an operator reports it, or lsblk's answer comes before the starts for another reason.
- Approved: chief's decision C804, 2026-12-15 (not the user's words; the user may reverse it): option (A), a known
  limitation with the README sentence 1.72 has. Undo: "wait for lsblk before statblk starts smartctl".

### A btrfs mounted without one of its disks reads healthy before Linux 5.6
- Kind: known limitation
- What the operator sees: on such a kernel (CentOS 7's 3.10) `statblk --check` exits 0 where a btrfs on several disks was
  mounted with `-o degraded` and one of them is missing, as in 1.73. From Linux 5.6 on 1.74 says `DEGRADED`, exit 1.
- The way out: statbtrfs tells it on every kernel.
- Why: measured on CentOS 7: the mount's options say `degraded` also where every disk is there, as with an `/etc/fstab` that
  keeps the option, and `/sys` says nothing. It would take a question to the filesystem itself.
- Revisit when: somebody runs btrfs on such a kernel, and not statbtrfs.
- Approved: chief's decision C1598, 2026-12-27, not the user's words. To undo, the user says: "exit 3 wherever the degraded option
  stands".

### `/` on a btrfs that no mount names, beside another such one
- Kind: known limitation
- What the operator sees: where the kernel itself mounted `/` (its source is `/dev/root`) and a second btrfs is mounted in another
  namespace alone, `/` has a row only with `-P`, so a full one passes `--check`, as in 1.73. With one such filesystem 1.74
  finds it.
- Why: nothing in `/proc` or `/sys` says which of the two is `/`.
- Revisit when: somebody meets it.
- Approved: chief's decision C1598, 2026-12-27, not the user's words. To undo, the user says: "look by the device number".

### The rate since boot of a disk that has been busy for weeks reads too high
- Kind: known limitation
- What the operator sees: READ and WRITE in the first table of a run are averages over the time that the disk was busy since boot, and
  the kernel gives that time in 32 bits of milliseconds: after 49.7 days of it, it begins again at 0, and the averages read too
  high. The live rates of `-w` are right. So in every version.
- Why: the kernel gives no other figure, and two looks a moment apart would make every run slower.
- Revisit when: a kernel counts it in 64 bits.
- Approved: chief's decision C1598, 2026-12-27, not the user's words. To undo, the user says: "blank the rate after 49 days".

### An ext4 that the kernel made read-only can read healthy
- Kind: deferred
- What the operator sees: after an error on an ext4 mounted `errors=remount-ro` nothing can write it, and `statblk --check`
  exits 0, as 1.73 (measured on CentOS 7, kernel 3.10, and Debian 12, kernel 6.1). An xfs that shut itself down reads
  `ERROR`, exit 3.
- Why: not built in 1.74: statblk does not judge a filesystem that turned read-only, nor read ext4's error count. The
  mount stays `rw` in mountinfo; on 3.10 the filesystem's own options there turn `ro`, on 6.1 they stay `rw` too, while
  `/sys/fs/ext4/<device>/errors_count` counts (24 in the measurement).
- Revisit when: the next version, first: `errors_count` above 0, and, on older kernels, `ro` among the filesystem's
  options behind a mount that is `rw`. A bind mount and a read-only image must not count; which column says it is to be
  designed.

### An LVM RAID without a disk can read healthy
- Kind: deferred
- What the operator sees: an LVM RAID that was activated without one of its disks can leave `statblk --check` at exit 0,
  as 1.73 (read in the code, not run).
- Why: not built in 1.74: a volume of LVM's own RAID has no `md/degraded` in `/sys`, which is where statblk reads how many
  disks an md array lacks.
- Revisit when: the next version: first measure, on a real volume activated without one disk, what `/sys` shows of it
  (`dmsetup status` needs root), then build the check on that.

### On a Mac a healthy SSD can read `UNKNOWN` in one run and `OK` in the next
- Kind: deferred
- What the operator sees: with `smartctl` installed, some of the disks that macOS makes of its one SSD (`disk0` and the APFS
  containers on it) read `UNKNOWN`, others `OK`, and `statblk --check` exits 3 then: at least one did in 10 of 14 runs of 1.74 on
  a laptop with macOS 26 (2026-12-27). 1.73 was not run with smartctl there.
- The way out: `-x SMART` in a cron job, or `smartctl -H disk0` by hand.
- Why: statblk starts a smartctl for each of those disks, all at once, and they are one SSD, which seems to answer one at a time
  (thought, not run by itself yet).
- Revisit when: the next version: measure that, then ask one after the other on macOS, or once for each SSD.
