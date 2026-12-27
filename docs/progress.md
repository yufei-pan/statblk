# statblk: progress

Open work lives here and nowhere else (RULES, "Long work: the progress file"). Edit rows in place, in the commit that changes the work.

## Goal
- 2026-11-05, for every cas tool: "we improve the cas scripts iteratively. feel free to add scope / tasks if when doing some work, you noticed some other thing that can be improved with cas scripts." (the user; no goal for this repo alone is written in the repo)

## Open work

### Full gate before a cas-toolbox roll-up pins it
- **1.73's full gate.** State: passed 2026-12-25, the day of its release, at first runs, no RERUN or FAILED line: the suites on 3.14, 3.11 and 3.6; CentOS 7 on 3.11 and 3.6.8, the suite and real mounts as root. Master's CI for its push (run 51874740349) is green in all its jobs at the first attempt. The Mac: 872 passed on 3.11 and on 3.9.6; the command beside 1.72 there: the same but for `/dev` with `-P`, as README names it. The upgrade from PyPI: the files equal the tag. The week-53 roll-up pins 1.73. From: cas/CLAUDE.md's Monday roll-up rule.

### statblk 1.74 (after 1.73; built 2026-12-27, feat/174 fa2a6ee: the rows below, the multipath disk too, the smaller points that 1.73 left, and multiCMD 1.86 embedded; reviewed, and its findings mended; on real disks on CentOS 7 and Debian 12 nothing is worse than in 1.73; 1,024 tests passed on 3.14, 3.11 and 3.6; its last look and the runs that the mends owe go on)
- **The four deferred entries of docs/limitations.md** (what can still read healthy, all as in 1.72): a full btrfs under another mount, a btrfs of several disks that lost one its source does not name, a btrfs root with the source `/dev/root`; a redundant md array that has dropped a disk (`md/degraded` counts them); a multipath disk with no path left (to be measured first); on macOS a nearly full volume over 16 TiB while `diskutil` does not answer. State: not started. From: the build and reviews of 1.73, 2026-12-25, not asked.
- **A filesystem that is out of inodes reads healthy.** A new column is designed (2026-12-25; the main session's kept notes), not built. State: not started. From: the user, 2026-12-25, typed to chief: "for the reviews and unfinished works, I think we should still finish them."
- **What other readers found and 1.73 leaves** (looked up in its code on 2026-12-25): the kernel counts a disk's busy time in 32 bits, so the rate since boot is too high after some weeks (a sentence in README, or two samples); a label that is not ASCII ends the table on Python 3.6 without a locale; an unmounted volume loses its FSTYPE, UUID and LABEL where /dev/mapper has nodes and no links; a Ctrl-C in the first millisecond of the program ends in a traceback. State: not started. From: the same words of the user.

### Standing rows
- **Deferred work** is in `docs/limitations.md` (entries of kind "deferred"); each names when it is revisited.

## Standing decisions
The user's rulings on how the cas repos are worked, one line each; a line changes only on the user's word. The cas monorepo's CLAUDE.md holds the same list, with how to reach the test machines.
- Deferrals (2026-11-05): "please do not ask me about features you think should defer to next version anymore. instead, note them down and after getting the current version done, start the next version right away. only ask me to approve things that are going into limitations that we do not have plans to fix it any time soon."
- The release gate (2026-11-09): "releasing a new version gate is only if it does not make an existing issue worse. even if the fix does not completely resolve the problem, if it makes the result more tolerable, we shall not gate it for release because there are still issues."
- Review before upload (2026-10-18): "commit and push is fine but when packaging, please follow the rule that need a code review before uvpack / upload to pypi".
- A test that passed only on a rerun (2026-11-06, "Green with a warning (Recommended)"): CI stays green with a warning, and "Before any upload, every such test still needs a written cause either way."
- Release pushes (2026-11-10, "Release OK covers it (Recommended)"): an OK for a release covers its push of main, the version tag and the GitHub release.
- Tests (2026-11-12, "Core per release, full at roll-up (Recommended)"): CI's own command on Python 3.14 and 3.11 in Docker before each release; the full gate (every Python in CI, macOS, EL7 on Python 3.11) before a Monday roll-up pin moves.
- CentOS 7 (2026-11-04): "for centos 7, which is already EOL, we only target all the last packages released for it. this also includes EPEL which is also in archive right now."
- EL8 (2026-11-05): "yes rocky 8 it is. let's also only test on them when you think test on real kernel is needed."
- macOS (2026-11-11): tests run on the user's own always-on Mac, as a standard user made for them, never with sudo.

## Questions waiting for the user
- Decided and answered questions, and the Calls to confirm of older releases, are in docs/progress/questions-decided.md (moved there word for word on 2026-12-25).
- **QB1. For 1.74: a btrfs that was mounted without one of its disks, on a kernel before 5.6 (CentOS 7).** (Written 2026-12-27 by the main session. 1.74's release waits for these four.) What the operator sees: `statblk --check` exits 0 where a btrfs on several disks was mounted with `-o degraded` and one of them is missing, as in 1.73; from Linux 5.6 on 1.74 says `DEGRADED` (1). statbtrfs tells it on every kernel. Why not end it: measured on CentOS 7: the mount's options say `degraded` also where every disk is there, as with an `/etc/fstab` that keeps the option, and /sys says nothing; it would take a question to the filesystem itself. Revisit when: somebody runs btrfs on such a kernel and not statbtrfs. Did the user ask for it: no. Options: **(a) a known limitation, with the clause that README has (recommended)** / (b) exit 3 wherever the option stands there, every night for a host that keeps it in its fstab.
- **QB2. For 1.74: `/` on a btrfs that no mount names.** (As QB1.) What the operator sees: where the kernel itself mounted `/` (source `/dev/root`) and a second btrfs is mounted in another namespace alone, `/` has no row without `-P`, so a full one passes, as in 1.73; with one such filesystem 1.74 finds it. Why: nothing in /proc or /sys says which of the two is `/`. Revisit when: somebody meets it. Did the user ask for it: no. Options: **(a) a known limitation (recommended: very rare)** / (b) look by the device number with a call to the filesystem.
- **QB3. For 1.74: the rate since boot of a disk that has been busy for weeks.** (As QB1.) What the operator sees: READ and WRITE in the first table of a run are averages over the time that the disk was busy since boot, and the kernel counts that time in 32 bits of milliseconds: after about 50 days of work it begins again, and the rates read too high. The live rates of `-w` are right. Up to 1.73 nothing said so; README does now. Why not end it: the kernel gives no other figure; two looks a moment apart would make every run slower. Revisit when: a kernel counts it in 64 bits. Did the user ask for it: no. Options: **(a) a known limitation (recommended)** / (b) blank after 49 days of uptime.
- **QB4. For 1.74: a stuck smartctl that another user started.** (Written 2026-12-27 by the main session; found by its last review. 1.74 waits for it as for the other three.) What the operator sees: on a dying disk a smartctl can hang where nothing can kill it, and statblk then starts no second one there. From 1.74 on it counts only the ones of root and of whoever runs it, so where a third user has run smartctl without `sudo` and it hangs, each further user who runs statblk may add one more, once. Up to 1.73 every user's counted. Why: what root's `--check` says of a disk is no longer decided by a process that any user can start. It widens an approved entry ("A disk with a stuck smartctl that statblk cannot find gets another beside it": your pick of 2026-10-29, C805, C809, C1347). Revisit when: a disk is seen with two stuck smartctl of two users. Did the user ask for it: no. Options: **(a) add that line to the entry (recommended: opening a disk needs root on ordinary systems, so such a smartctl is rare)** / (b) count every user's again, as in 1.73.
- **Calls to confirm from 1.73 (released 2026-12-25; no answer needed unless you would reverse one):**
  - (1) `--check` can end otherwise than in 1.72: 3 where a mounted filesystem's disk has left the system, 1 for a full filesystem that 1.72 passed over (a source `/dev/root`, the host's LVM or LUKS seen from a container), no longer 1 for a mounted ISO or a health that smartctl could not read. If a nightly job of yours goes by the code, read the notes' first part.
  - (2) A disk whose capacity the kernel cannot read is still hidden: healthy standby paths of a storage array look the same, and `--check` would exit 3 on healthy hosts. The entry stays, with this as its reason.
  - (3) A table in a pipe or a file is whole, so `statblk | less` shows long lines.
  - (4) On Linux a filesystem that another one is mounted over has no fill grade any more (`N/A`), where 1.72 showed the one on top.
  - (5) A smartctl that a wrapper started and `--timeout` stops gets up to 1 s to end, so such a run takes up to a second longer.
  - (6) For programs that use the library: `main()` sets SIGCHLD, so a call from another thread than the main one raises ValueError; the fields of `MountEntry` changed.
  - (7) Reviews with fewer readers than the rule asks: one outside second opinion was out (its plan's limit).
  - (8) Agents' rule slips, nothing in the repo or on a machine affected: foreground waits, a container outside the queue, a heredoc.

## Closed
- Closed rows, one line each, newest first: docs/progress-closed.md.
