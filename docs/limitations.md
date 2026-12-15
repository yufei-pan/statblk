# Limitations

Approved known limitations and deferrals. Reviewers: read this first, and don't raise these again.

### The stuck-smartctl check sees only processes in statblk's /proc
- Kind: known limitation
- What the operator sees: statblk 1.58 starts no new smartctl on a disk where one older than `--timeout` (from 1.72,
  60 s at `--timeout 0`) is still running, but it can only find that one in its own `/proc`. Two cases where it can't:
  `/proc` mounted with `hidepid` (common on shared nodes), where a non-root user running `statblk --sudo -w` or a
  non-root cron `statblk --sudo --check` cannot see the stuck smartctl, which runs as root; or statblk in a fresh
  container with its own process namespace (a stuck smartctl from earlier runs or from the host is not visible). There,
  as in 1.57, each refresh or run whose smartctl gets stuck adds one more stuck process.
- Why: nothing statblk can do makes `/proc` show processes the kernel hides from it.
- Revisit when: someone runs statblk that way on a host with a dying disk.
- Approved: 2026-10-29, the user chose "Known limitation (Recommended)".

### `--check` does not judge a whole disk whose size reads zero
- Kind: known limitation
- What the operator sees: statblk hides a device whose size reads 0 (an empty card-reader slot, empty virtual media) unless `--show_zero_size_devices`. A partition row carries its parent's SMART, so a failing disk is still judged through any partition row that is shown; a whole disk of size 0 with no partition row shown goes unjudged by a plain `statblk --check` (exit 0, nothing printed; when it is the only block device the table has no row left, and the run exits 3 with `Nothing was checked: no block device is listed or shown`, and from 1.66 also when no other row holds a value, with `no row holds a value in FSUSE% or SMART`). `statblk --check --show_zero_size_devices` judges it.
- Why: the zero-size rule keeps an empty slot from showing as a disk, and `--check` judges the rows the table shows. Reproduced with fake commands only, not on a real disk; 1.62 and 1.61 did the same.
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

### In a few narrow cases, a disk can get a second smartctl beside a stuck one
- Kind: known limitation
- What the operator sees: cases (a) to (d) each need a smartctl stuck in uninterruptible I/O on a dying disk whose row
  is shown, (e) one that keeps printing past `--timeout` (multiCMD's timeout counts from the last output), and (f) none:
  another process's healthy smartctl older than 60 s. The disk's cell reads `TIMEOUT` or that smartctl's own answer (in
  (c) only once the new one ends: the call returns no cell before):
  - (a) under `--sudo`, with `-w` refreshes coming faster than sudo starts smartctl, two run at once on that disk
    (1.71: one; 1.70: two as well);
  - (b) a smartctl started late under the open-file limit and stopped at the refresh's deadline, stuck and younger than
    `--timeout`, gets another at the next refresh;
  - (c) a library caller's call at `-t 0` within 60 s of a call that left one that cannot be killed starts another, and
    waits for it with no limit;
  - (d) where the `/proc` scan runs out of file descriptors at a `--timeout`, another one starts (1.71 read the disk
    `TIMEOUT`);
  - (e) on macOS (no `/proc`), a smartctl that keeps printing past `--timeout` is not stopped, and the next refresh
    starts another;
  - (f) at `-t 0`, another process's healthy smartctl older than 60 s makes its disk read `TIMEOUT`, so `--check` exits
    1, where 1.71 started its own (the default `-t 2` has counted one older than 2 s since 1.58).

  For (a) to (e), 1.71 kept each to one; 1.70 did as 1.72 or started more. For (f), 1.70 and 1.71 at `-t 0` never counted
  another process's smartctl as stuck by its age: each started its own and read the disk's own answer.

  Where `/proc` cannot show the stuck one, see [the entry above](#the-stuck-smartctl-check-sees-only-processes-in-statblks-proc).
- Why: for (a) to (e), 1.71 kept them to one with its record of the disks whose smartctl a refresh had stopped (on macOS,
  for (e), with its end stop), the state three reviews of 1.71 found faults in. 1.72's design check removed the record
  and the end stop, and 1.72 starts no smartctl on a disk no row reads (on its probe, unkillable smartctl on hidden
  disks: none started where 1.71 started 4 and 1.70 20). For (f): at `-t 0` there is no `--timeout` to tell a stuck
  smartctl from a slow one, so 1.72 counts one older than 60 s (smartmontools' SCSI command limit, the kernel's NVMe
  admin default) as stuck. That settles 1.71's deferral at `-t 0` (without it, a stuck smartctl of an earlier run is
  never found there and every run starts one more); the default `-t 2` has made the same trade at 2 s since 1.58.
- Revisit when: an operator reports a disk with two stuck smartctl, or a healthy disk reads `TIMEOUT` at `-t 0`.
- Approved: chief's decision C805, 2026-12-15 (not the user's words; the user may reverse it; it touches the release gate
  of 2026-11-09, so the user is told): option (A), a known limitation with one README clause. Undo: "bring back a record
  of the disks whose smartctl a refresh could not end".
- Confirmed for (f): chief's decision C809, 2026-12-15 (not the user's words; the user is told with the correction):
  C805 stands on the corrected basis ((f) is worse than 1.70 too), with (f)'s own Why and Revisit line, and (f) said
  plainly where `-t 0` is described. Undo: "take the 60-second age rule at -t 0 out of statblk again".

### `-F` still reads SMART for a disk whose rows it then hides
- Kind: known limitation
- What the operator sees: with `-F` (formatted only), a disk with no filesystem on it still gets its smartctl at each
  refresh, and the refresh waits for it; under `--sudo`, a run whose only SMART disks are unformatted signs in and shows
  only the header or the formatted rows. 1.70 and 1.71 the same; 1.72 decides `-M`, a `-D` pattern, `-v` with no
  pattern, a size of 0 (on Linux; macOS sizes come after the starts) and `-A` for an unmounted device before the starts.
- Why: deciding `-F` before the starts means waiting for lsblk's answer first, a serial wait in every refresh (0.00 to
  0.01 s measured on a Linux test host), and a hung lsblk would then hold every start to the deadline.
- Revisit when: an operator reports it, or lsblk's answer comes before the starts for another reason.
- Approved: chief's decision C804, 2026-12-15 (not the user's words; the user may reverse it): option (A), a known
  limitation with the README sentence 1.72 has. Undo: "wait for lsblk before statblk starts smartctl".
