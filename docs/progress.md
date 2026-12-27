# statblk: progress

Open work lives here and nowhere else (RULES, "Long work: the progress file"). Edit rows in place, in the commit that changes the work.

## Goal
- 2026-11-05, for every cas tool: "we improve the cas scripts iteratively. feel free to add scope / tasks if when doing some work, you noticed some other thing that can be improved with cas scripts." (the user; no goal for this repo alone is written in the repo)

## Open work

### Full gate before a cas-toolbox roll-up pins it
- **1.73's full gate.** State: passed 2026-12-25, the day of its release, at first runs, no RERUN or FAILED line: the suites on 3.14, 3.11 and 3.6; CentOS 7 on 3.11 and 3.6.8, the suite and real mounts as root. Master's CI for its push (run 51874740349) is green in all its jobs at the first attempt. The Mac: 872 passed on 3.11 and on 3.9.6; the command beside 1.72 there: the same but for `/dev` with `-P`, as README names it. The upgrade from PyPI: the files equal the tag. The week-53 roll-up pins 1.73. From: cas/CLAUDE.md's Monday roll-up rule.
- **1.74's full gate.** State: begun 2026-12-27, the day of its release. Done before it, at first runs on its code (texts, the version and one entry of docs/limitations.md came after them), none failed: the suites on 3.14, 3.11 and 3.6 (1,024 passed each); as root and as a user on CentOS 7 (3.11 and 3.6.8) and Debian 12 (1,024 each), with the command beside 1.73 on real md arrays, btrfs, multipath disks and full inode tables: each exit code as README says; the Mac on 3.11 and 3.9.6 (1,016 each), with the command beside 1.73 there: no exit code worse. Master's CI for its push (run 52116010364) is green in all five jobs at the first attempt, no test run again. Left: the upgrade from PyPI, and a second look on the Mac at an SSD that reads `UNKNOWN` in some runs (a deferred entry). A roll-up may pin it once that is through (not the week-53 one, which pins 1.73). From: cas/CLAUDE.md's Monday roll-up rule.

### statblk 1.75 (after 1.74; built 2026-12-27, feat/175: the rows below; its review found four faults, one of them grave (an XFS that shut itself down would have read healthy), all mended; it waits for its runs on real volumes, the Mac, and QB5 and QB6)
- **Three deferred entries of docs/limitations.md:** an ext4 that the kernel made read-only after an error reads healthy (first: `errors_count` above 0, and on older kernels `ro` among the filesystem's options behind a mount that is `rw`; which column says it is to be designed); an LVM RAID that was activated without one of its disks (to be measured first); on a Mac a healthy SSD that reads `UNKNOWN` in one run and `OK` in the next (to be measured alone; then one smartctl after the other there, or one for each SSD). State: not started. From: the build, the reviews and the Mac run of 1.74, 2026-12-27, not asked.
- **Two mounts at one place with one parent (seen on CentOS 7):** the path reaches the first one, and the second one's row shows the first one's figures, as in 1.73. statbtrfs 0.56 has the rule. State: not started. From: the runs of 1.74, 2026-12-27, not asked.
- **What could go:** on macOS `statfs` alone gives the figures, now that it has run on a Mac, and with it what is left of the device check in `_statvfs`. State: not started. From: the review of 1.74, 2026-12-27, not asked.

### statblk 1.76 (after 1.75)
- **On a Mac a mounted disk image (`.dmg`) makes `--check` exit 3** where `smartctl` is installed: the image reads `UNKNOWN`, as it has no SMART; a loop device on Linux reads nothing there. To be looked up first: how `diskutil` or `system_profiler` tells an image from a disk. State: not started. From: the run of 1.75 on the Mac, 2026-12-27, not asked; 1.74 does the same.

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
- Decided and answered questions, and the Calls to confirm of older releases, are in docs/progress/questions-decided.md (moved there word for word on 2026-12-25). QB1 to QB4 of 1.74 were decided on 2026-12-27 (C1598). Open are QB5 and QB6 of 1.75, with chief.
- **QB5. For 1.75: an LVM RAID whose disk failed in use and is still in the system.** (Written 2026-12-27 by the main session. 1.75's release waits for this one and QB6; its runs on the test machines do not.) What the operator sees: a disk under an LVM RAID answers with errors while the volume is in use, and the kernel goes on without it. Where the disk stays in the system and its SMART is `OK`, `statblk --check` exits 0, as every version. (One that was activated without a disk is `DEGRADED` from 1.75 on, and one whose disk has left the system `UNKNOWN` from 1.73 on.) The way out: `lvs -a -o name,lv_health_status` as root. Why not end it: `/sys` says nothing of it; it would take one more command, as root, at every run; LVM's own dmeventd writes such a failure to the system log by default. Revisit when: somebody runs LVM RAID and relies on statblk for it. Did the user ask for it: no; found by the build of 1.74, a deferral until now. Options: **(a) a known limitation (recommended, by the review too)** / (b) 1.76 runs `dmsetup status --target raid` where statblk runs as root.
- **QB6. For 1.75: a btrfs, FAT or other filesystem than ext4 and XFS that the kernel made read-only after an error.** (As QB5.) What the operator sees: it takes no more writes, and `statblk --check` exits 0, as in every version. An ext4 reads `FS ERRORS` from 1.75 on, an XFS that shut itself down `ERROR` as before. The way out: `statbtrfs` for a btrfs; `findmnt -o TARGET,VFS-OPTIONS,FS-OPTIONS` shows `rw` beside `ro`. Why not end it: only ext4 keeps a count in `/sys`, and `rw` beside `ro` also stands where somebody remounted a filesystem read-only that has a second mount. Revisit when: somebody meets it. Did the user ask for it: no; it came up with 1.75's cure for ext4. Options: **(a) a known limitation (recommended, by the review too)** / (b) judge `rw` beside `ro`, and cry wolf on such a second mount.
- **Calls to confirm from 1.74 (released 2026-12-27; no answer needed unless you would reverse one):**
  - (1) `--check` can end otherwise than in 1.73, so run it once by hand before cron does. 1 where a filesystem has used 90% of its inodes, where an md array or a btrfs runs without one of its disks (also while a new one is being rebuilt, also where you made it so on purpose), or for a full btrfs that 1.73 passed over; 3 for a btrfs that lost a disk and a multipath disk without a path; no longer 3 for a CD drive.
  - (2) `--check` waits up to 30 s for an answer, where it waited 2: a healthy disk that is busy no longer counts as a problem. On a host with a stuck disk the check takes that long. A table still waits 2 s.
  - (3) A `-x FSUSE%` in a crontab: cron cuts the line at a bare `%`, so statblk got `-x FSUSE`, which 1.73 ignored. 1.74 takes the name, and then checks neither space nor inodes. The notes and README say so first.
  - (4) A full filesystem that another one is mounted over reads `N/A`, so `--check` ends 0 for it, whatever its type.
  - (5) On a narrow terminal, and under `watch`, `UUID`, `SERIAL` and `MODEL` are left out where the table does not fit; `-R`, `-o`, JSON and a pipe keep all.
  - (6) Decided by chief, not by you (C1598), each with its entry and its undo in docs/limitations.md: a btrfs without one of its disks on a kernel before 5.6 (CentOS 7) reads healthy, `statbtrfs` tells it; `/` on a btrfs that no mount names (a source `/dev/root`, and a second btrfs in another namespace) has no row without `-P`; the rates since boot read too high once a disk has been busy for some 49 days; a smartctl of another user that is stuck does not count, so each further user can add one.
  - (7) On a Mac with `smartctl` installed a healthy SSD can read `UNKNOWN` in one run and `OK` in the next. Found in the last run before the release; no exit code there was worse than in 1.73, so it did not hold the release: deferred to 1.75.
  - (8) Security: what `--check` says to root no longer depends on other users' processes or mounts. Whoever shares hosts with others should upgrade; the notes say so.
  - (9) Reviews with fewer readers than the rule asks: three outside second opinions were out (their plans' limits). The security review was finished by a second reader, as the first one was stopped.
  - (10) Agents' rule slips, nothing in the repo or on a machine affected: heredocs (some by the main session, into its own notes), `$(` inside double quotes, `rm -f` on a variable path of their own twice, foreground waits, one read of a device's size on the host.

## Closed
- Closed rows, one line each, newest first: docs/progress-closed.md.
