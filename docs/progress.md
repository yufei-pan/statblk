# statblk: progress

Open work lives here and nowhere else (RULES, "Long work: the progress file"). Edit rows in place, in the commit that changes the work.

## Goal
- 2026-11-05, for every cas tool: "we improve the cas scripts iteratively. feel free to add scope / tasks if when doing some work, you noticed some other thing that can be improved with cas scripts." (the user; no goal for this repo alone is written in the repo)

## Open work

### Full gate before a cas-toolbox roll-up pins it
- **1.73's full gate.** State: passed 2026-12-25, the day of its release, at first runs, no RERUN or FAILED line: the suites on 3.14, 3.11 and 3.6; CentOS 7 on 3.11 and 3.6.8, the suite and real mounts as root. Master's CI for its push (run 51874740349) is green in all its jobs at the first attempt. The Mac: 872 passed on 3.11 and on 3.9.6; the command beside 1.72 there: the same but for `/dev` with `-P`, as README names it. The upgrade from PyPI: the files equal the tag. The week-53 roll-up pins 1.73. From: cas/CLAUDE.md's Monday roll-up rule.
- **1.74's full gate.** State: passed 2026-12-27, the day of its release. Done before it, at first runs on its code (texts, the version and one entry of docs/limitations.md came after them), none failed: the suites on 3.14, 3.11 and 3.6 (1,024 passed each); as root and as a user on CentOS 7 (3.11 and 3.6.8) and Debian 12 (1,024 each), with the command beside 1.73 on real md arrays, btrfs, multipath disks and full inode tables: each exit code as README says; the Mac on 3.11 and 3.9.6 (1,016 each), with the command beside 1.73 there: no exit code worse. Master's CI for its push (run 52116010364) is green in all five jobs at the first attempt, no test run again. The upgrade from PyPI passed on 3.14, 3.11, 3.6 and the Mac (on CentOS 7 with 1.75, from both older versions). The SSD that read `UNKNOWN` in some runs on the Mac is mended in 1.75. A roll-up may pin it (not the week-53 one, which pins 1.73). From: cas/CLAUDE.md's Monday roll-up rule.
- **1.75's full gate.** State: passed 2026-12-27, the day of its release. Done before it, at first runs on its code (the version line and two comments came after the machines), none failed: the suites on 3.14, 3.11 and 3.6 (1,061 passed each); the Mac on 3.11 and 3.9.6 (1,053 each), where `--check` ended with 0 in 10 of 10 runs (1.74: 3 in 9 of 10); as root on CentOS 7 (3.11 and 3.6.8) and Debian 12, 32 cases on real LVM RAID1 and RAID5, ext4 and XFS: each reads as README says. On CentOS 7 with 3.6 four of seven runs of that script were made again: LVM kept the devices of a disk that was taken out, and statblk showed what the kernel held. Master's CI for its push (run 52178719258): green in all its jobs at the first attempt, no test run again. The upgrade from PyPI passed on 3.14, 3.11, 3.6, CentOS 7 and, with three installers on both Pythons, the Mac: the installed file is the tag's, an uninstall leaves nothing. `--check` beside 1.74 there: the same rows. A roll-up may pin it (not the week-53 one, which pins 1.73). From: cas/CLAUDE.md's Monday roll-up rule.

### statblk 1.76 (after 1.75)
- **On a Mac a mounted disk image (`.dmg`) makes `--check` exit 3** where `smartctl` is installed: the image reads `UNKNOWN`, as it has no SMART; a loop device on Linux reads nothing there. To be looked up first: how `diskutil` or `system_profiler` tells an image from a disk. State: begun on feat/176 (2026-12-27), paused on chief's order. From: the run of 1.75 on the Mac, 2026-12-27, not asked; 1.74 does the same.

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
- Decided and answered questions, and the Calls to confirm of older releases, are in docs/progress/questions-decided.md (moved there word for word on 2026-12-25). QB1 to QB4 of 1.74 were decided on 2026-12-27 (C1598). QB5 and QB6 of 1.75 were decided on 2026-12-27 too (C1627). None is open.
- **Calls to confirm from 1.75 (released 2026-12-27; no answer needed unless you would reverse one):**
  - (1) `--check` can exit 1 where 1.74 exited 0, so run it once by hand before cron does: for an ext4 in which the kernel has found an error since its last whole `e2fsck` (`FS ERRORS`, a new value in `SMART`; an old error counts too, as the count stands on the disk), and for an LVM RAID that was activated without one of its disks (`DEGRADED`).
  - (2) `DEGRADED` comes before `FS ERRORS` where a disk has both, as the first one can lose data at the next failure.
  - (3) A volume that you activate without a disk on purpose reads `DEGRADED`; the stand-in that LVM leaves for a lost disk counts for nothing where no volume uses it.
  - (4) On a Mac a sparse image of 16 TiB or more goes by the room of its host's disk, as smaller ones did. That reverses a choice of 1.74 that had its own test.
  - (5) On a Mac the disks are asked one after the other. Where one never answers, those behind it read `UNKNOWN`.
  - (6) Decided by chief, not by you (C1627), each with its entry in docs/limitations.md: an LVM RAID whose disk failed in use and is still in the system, and a btrfs, FAT or other filesystem that the kernel made read-only, still read healthy (to undo: "1.76 runs dmsetup status --target raid where statblk runs as root"; "judge rw beside ro").
  - (7) The review found four faults in the first build, one of them grave: an XFS that had shut itself down read healthy, as a line of the main session's brief had a check taken out. All four were mended before the release.
  - (8) Reviews with fewer readers than the rule asks: three outside second opinions were out (their plans' limits).

## Closed
- Closed rows, one line each, newest first: docs/progress-closed.md.
