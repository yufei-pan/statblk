# Limitations

Approved known limitations and deferrals. Reviewers: read this first, and don't raise these again.

### With no terminal, `--sudo` runs one `sudo -v` for each command
- Kind: deferred (1.68)
- What the operator sees: `statblk --sudo` (cron, ssh without `-t`) makes one multiCMD call for `lsblk` and one for
  each disk's `smartctl`, and each call runs its own `sudo -v`. With multiCMD 1.72, where `sudo -v` fails, a call's
  commands run as `sudo -n`, so a password sudo counts one failed login a call: with three disks four on sudo 1.8.23,
  and on the other versions three, which locks the account at pam_faillock's `deny=3` (measured by multiCMD 1.72's
  final review, 2026-11-28; 1.67 with multiCMD 1.70 or 1.71 the same or more).
- Why: the commands are sent one call at a time.
- Plan (1.68): sudo only where it is needed (the `smartctl` commands), in one multiCMD call, so a run makes one
  `sudo -v`.
- Revisit when: 1.68.
- Noted: 2026-11-28, multiCMD 1.72's final review; a deferral, not asked.

### The stuck-smartctl check sees only processes in statblk's /proc
- Kind: known limitation
- What the operator sees: statblk 1.58 starts no new smartctl on a disk where one older than `--timeout` is still
  running, but it can only find that one in its own `/proc`. Two cases where it can't: `/proc` mounted with
  `hidepid` (common on shared nodes), where a non-root user running `statblk --sudo -w` or a non-root cron
  `statblk --sudo --check` cannot see the stuck smartctl, which runs as root; or statblk in a fresh container with its
  own process namespace (a stuck smartctl from earlier runs or from the host is not visible). There, as in 1.57,
  each refresh or run whose smartctl gets stuck adds one more stuck process.
- Why: nothing statblk can do makes `/proc` show processes the kernel hides from it.
- Revisit when: someone runs statblk that way on a host with a dying disk.
- Approved: 2026-10-29, the user chose "Known limitation (Recommended)".

### `--check` does not judge a whole disk whose size reads zero
- Kind: known limitation
- What the operator sees: statblk hides a device whose size reads 0 (an empty card-reader slot, empty virtual media) unless `--show_zero_size_devices`. A partition row carries its parent's SMART, so a failing disk is still judged through any partition row that is shown; a whole disk of size 0 with no partition row shown goes unjudged by a plain `statblk --check` (exit 0, nothing printed; when it is the only block device the table has no row left, and the run exits 3 with `Nothing was checked: no block device is listed or shown`, and from 1.66 also when no other row holds a value, with `no row holds a value in FSUSE% or SMART`). `statblk --check --show_zero_size_devices` judges it.
- Why: the zero-size rule keeps an empty slot from showing as a disk, and `--check` judges the rows the table shows. Reproduced with fake commands only, not on a real disk; 1.62 and 1.61 did the same.
- Revisit when: someone sees it on a real disk, or measures what smartctl answers for one.
- Approved: 2026-11-16, chief's decision C78 (the user's desk session; not the user's words): option (1), a known limitation with one README line.
