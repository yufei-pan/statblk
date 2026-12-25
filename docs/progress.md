# statblk: progress

Open work lives here and nowhere else (RULES, "Long work: the progress file"). Edit rows in place, in the commit that changes the work.

## Goal
- 2026-11-05, for every cas tool: "we improve the cas scripts iteratively. feel free to add scope / tasks if when doing some work, you noticed some other thing that can be improved with cas scripts." (the user; no goal for this repo alone is written in the repo)

## Open work

### statblk 1.73 (after 1.72)
- **A fixed disk whose capacity the kernel cannot read is shown, and `--check` judges it,** where 1.72 hides it as it hides an empty card reader; sysfs tells the two apart (a known limitation until now). Two entries become one. State: built without it (feat/173, dbc1e81, 2026-12-25): healthy standby paths of a storage array look the same in sysfs, so a nightly `--check` would exit 3 on healthy hosts; the entry stays, with this as its reason, and the two entries on a stuck `smartctl` are one. Reviewed three times (2026-12-25), each mend in (feat/173, ca311a5); left: the embedded multiCMD 1.85, the version, CentOS 7, the Mac, and a covered mount and a UDF image on a real kernel. From: chief's order of 2026-12-24 to read the limitations anew.
- **What a fresh reader found in 1.72's code** (whole, 2026-12-24 and 2026-12-25; a limit cut it short, its report written from what it had read; another reads what was left). Nothing was run: each finding is run first, then mended. A filesystem whose disk has left the system while it was mounted gets no row, so `--check` can exit 0 over a dead disk; where the kernel names the root filesystem's source `/dev/root` (cloud images, Raspberry Pi OS), `/` is never judged; `smartctl`'s own "UNKNOWN!" exits 1 where the table says 3; a pattern that cannot be read exits 1 under `--check`, the code for a disk problem. Added scope: a filesystem that is out of inodes reads healthy (as this host's was on 2026-11-06). From the second reader: a mounted ISO makes `--check` exit 1 on every run; a table in a pipe is cut to the terminal's width, so `statblk | grep SERIAL` can miss a disk; a mount hidden under another shows the upper one's use. State: built for 1.73 (2026-12-25), reviewed with it; the inodes, a new column, are designed and not built (after 1.73), and what has no room in 1.73 is in the main session's kept notes for the version after it. From: the user, 2026-12-25, typed to chief: "for the reviews and unfinished works, I think we should still finish them."

- **Left for the version after 1.73** (other readers, looked up in its code on 2026-12-25; what is small of theirs goes into 1.73): the kernel counts a disk's busy time in 32 bits, so the rate since boot is too high after some weeks (a sentence in README, or two samples); a label that is not ASCII ends the table on Python 3.6 without a locale; an unmounted volume loses its FSTYPE, UUID and LABEL where /dev/mapper has nodes and no links. State: not started. From: the same words of the user.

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

## Closed
- Closed rows, one line each, newest first: docs/progress-closed.md.
