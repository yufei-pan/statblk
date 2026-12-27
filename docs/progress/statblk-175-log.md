# statblk 1.75: its rows as they stood at the release

Moved here word for word from docs/progress.md on 2026-12-27. What came of them: docs/progress-closed.md.

### statblk 1.75 (after 1.74; built 2026-12-27, feat/175: the rows below; its review found four faults, one of them grave (an XFS that shut itself down would have read healthy), all mended; the Mac has passed; it waits for its runs on real volumes)
- **Three deferred entries of docs/limitations.md:** an ext4 that the kernel made read-only after an error reads healthy (first: `errors_count` above 0, and on older kernels `ro` among the filesystem's options behind a mount that is `rw`; which column says it is to be designed); an LVM RAID that was activated without one of its disks (to be measured first); on a Mac a healthy SSD that reads `UNKNOWN` in one run and `OK` in the next (to be measured alone; then one smartctl after the other there, or one for each SSD). State: not started. From: the build, the reviews and the Mac run of 1.74, 2026-12-27, not asked.
- **Two mounts at one place with one parent (seen on CentOS 7):** the path reaches the first one, and the second one's row shows the first one's figures, as in 1.73. statbtrfs 0.56 has the rule. State: not started. From: the runs of 1.74, 2026-12-27, not asked.
- **What could go:** on macOS `statfs` alone gives the figures, now that it has run on a Mac, and with it what is left of the device check in `_statvfs`. State: not started. From: the review of 1.74, 2026-12-27, not asked.

