# Limitations

Approved known limitations and deferrals. Reviewers: read this first, and don't raise these again.

### The stuck-smartctl check sees only processes in statblk's /proc
- Kind: known limitation
- What the operator sees: statblk 1.58 starts no new smartctl on a disk where one older than `--timeout` is still
  running, but it can only find that one in its own `/proc`. Two cases where it can't: `/proc` mounted with
  `hidepid` (common on shared nodes), where a non-root user running `statblk --sudo -w` or a non-root cron
  `statblk --sudo --check` cannot see the stuck smartctl, which runs as root; or statblk in a fresh container with its
  own process namespace (a stuck smartctl from earlier runs or from the host is not visible). There, as in 1.57,
  each refresh or run whose smartctl gets stuck adds one more stuck process, and from 1.71 each `-w` refresh with such a
  smartctl also waits the end stop's 2.5 s for it (1.70 did not).
- Why: nothing statblk can do makes `/proc` show processes the kernel hides from it.
- Revisit when: someone runs statblk that way on a host with a dying disk, or with 1.72's design check of the record.
- Approved: 2026-10-29, the user chose "Known limitation (Recommended)". The 2.5 s clause: chief's decision C783,
  2026-12-15, "(A)", widening that entry by one clause (it touches the release gate; the user may reverse it).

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
  - `-w` with no terminal and a password sudo signs in once each refresh, and each failed sign-in counts as a failed
    login: the account locks at `deny=3` after three refreshes (one on sudo 1.9.9). 1.67 counted no fewer.
  - With no terminal, a password rule beside a NOPASSWD rule for `smartctl` reads SMART, but `sudo -v` fails: sudo's
    refusal is printed on every run (cron mails it), and sudo 1.9.9 and 1.9.16 count one failed login a run (1.8.23
    and 1.9.5: none).
  - An `lsblk` built without libudev (Alpine's) runs as you under `--sudo`, so an unmounted filesystem's `FSTYPE`
    reads blank (`UUID` and `LABEL` too where /dev/disk has no links) and `-F` hides it, where 1.67's `sudo lsblk`
    read them from the disk. EL 7 to 9, Ubuntu and Debian link libudev, which answers from udev's records whoever runs
    `lsblk`.
- Why: statblk takes its sudo from the embedded multiCMD (1.75 and later), which signs in with `sudo -v` and then, on a terminal
  or where `sudo -v` failed, runs each command as `sudo -n`; telling "would ask" from "would not" takes running sudo
  without `-n`, which hangs where nobody can answer, and `-n` is what sudo 1.9.9 counts (C311, C312). A refresh signs
  in once, so `-w` does once a refresh.
  `lsblk` runs as you because `sudo lsblk` was refused where sudo cannot ask, and with libudev reads nothing more as
  root. The `lsblk` case is from util-linux's source and `ldd`, not run on a real disk.
- Workaround: root, or a user whose sudo rules are all NOPASSWD, for cron and `-w`; `sudo -v` in the foreground before
  a background run; `sudo statblk` (or root) where `lsblk` has no libudev.
- Revisit when: someone hits one of them, or multiCMD changes C311 or C312.
- Approved: chief's decision, 2026-11-30 (C325), not the user's words: one entry citing multiCMD's C311 and C312, with
  `-w` and lsblk without libudev folded in.

### A stuck smartctl of an earlier run is not found at `--timeout 0`, or by a `/proc` scan that runs out of descriptors
- Kind: deferred (1.72)
- What the operator sees: two cases of a smartctl that an earlier run (cron, another statblk) or another tool left stuck
  in uninterruptible I/O on a disk this process did not stop a smartctl on. At `statblk -t 0`, which checks only the disks
  where an earlier refresh of the same process stopped one (1.71; on such a disk any smartctl counts, whoever started it),
  it is not found, so each run starts one more beside it: no row waits for it on a disk this run does not read (`-M`, a
  `-D` pattern; the refresh's end stop waits up to 2.5 s for it), and on a shown disk the row waits for the new one with no
  limit (`-t 0` is no limit; 1.70 the same). With a `--timeout`, a smartctl older than it is found, whoever started it,
  but not when the scan of `/proc` cannot look (the process is out of descriptors, as when a refresh holds the few it has
  for starts): it is missed and a second one starts beside it, as since 1.58 (not worse than 1.70). The README says so.
- Why: at no limit there is no age to tell a stuck smartctl by, and asking for every smartctl would read another tool's
  passing one as stuck (what 1.71 as built did to two calls at once). Found by 1.71's fix round, as the part of the old `-t 0`
  gap that a record of this process's own stops cannot reach; the same since 1.58, which left `-t 0` out of the check.
  The age scan drops what it could not look at, where the record's scan keeps the record whole and counts every recorded
  disk as stuck. It is the same part (the record of stopped disks, `_STOPPED_SMARTCTL`, and the scans beside it) that
  every behaviour finding of three reviews of 1.71 landed in, so 1.71 releases it as built (it leaves fewer stuck smartctl than 1.70 wherever
  /proc shows them, at the price of the end stop's wait) and changes it only after the design check below.
- Plan (1.72): first a design check of that part, before the build, by an agent with no context from 1.71's work (the
  step back, RULES): is the record needed at all, and can the design lose its state? The re-review's lead: every smartctl
  the end stop could not end is already as old as the stop's wait (2.5 s; about 1 s for sudo's orphan, measured by 1.71's second re-review) at the next start, so
  an age of min(`--timeout`, that wait) may do the record's job with no state, at the price of another process's healthy
  older smartctl read as `TIMEOUT`. Then the fix: at `--timeout 0` also ask for a smartctl of another process older than the
  default `--timeout` (2 s), so a stuck one of an earlier run is found as at any `--timeout`, and a scan that could not
  look is handled as the design check says (as the record's does: every disk stuck, or `UNKNOWN`). First measure how long
  a healthy `smartctl -n standby -H` takes on a busy disk, to see whether 2 s misreads one. If it does, ask the user
  whether to leave it a known limitation.
- Revisit when: 1.72, started right after 1.71 is released.
- Noted: 2026-12-14, 1.71's fix round (f171sb); widened 2026-12-15 by 1.71's second re-review (the age scan's case, and
  the design check); a deferral, not asked.
