# PERFORMANCE-002 | Host observations and stop conditions

**Measured on shared Windows 11 Pro 10.0.26300 · TEST ONLY.** Intel Core 3 100U, six physical cores, eight logical. Physical memory reported to Windows was 8,213,159,936 bytes. The first observation had 825,655,296 bytes available and 56.5% CPU. The later host probe found 1,075,752,960 bytes available and 8.9% CPU. Variation is substantial.

|Location or process group|Measurement in host-host|
|---|---|
|C|277,249,781,760 total bytes, 62,299,762,688 free|
|D|232,717,807,616 total bytes, 90,809,647,104 free|
|Temporary D write|3 × 8 MiB, median 637.821 MiB/s, range 624.946–675.881|
|Python|1 process, 65.60 MiB RSS|
|PostgreSQL|10 processes, 16.26 MiB summed RSS|
|Chrome|9 processes, 217.43 MiB summed RSS|
|WebView2|6 processes, 57.82 MiB summed RSS|
|Other|209 entries, 4,921.49 MiB summed RSS|
|Android emulator and Node|No separately observed process in this sample|

RSS overlaps across processes. Idle time can be present in the other group. These are snapshots, with no attribution of the CPU spikes to any specific application. The short buffered write with flush does not establish sustained IOPS, WAL performance or backup speed. No unrelated processes were stopped. D hosts disposable databases, reports and artifacts. Both previously retained Webpack caches remain untouched.

## Controls

Run large jobs in sequence. The power shell wrapper samples CPU for four seconds, requires below 75%, 720 MiB available and 5 GiB free for non-audit jobs. Reader setup allows one minute for CPU below 75% and 512 MiB available, increasing to 1,024 MiB at 50. Above 100 or for Tier 3, also require opt-in isolated staging, 8 logical processors, 15 GiB usable physical RAM, 6 GiB available and 30 GiB free. Tier 2 requires 900 MiB before seeding and stops new batches below 400 MiB.

The load monitor checks memory, disk and CPU at about half-second intervals. Six consecutive samples above 95% busy, under 384 MiB available or under 5 GiB free stop further work. HTTP timeout is 5 s. A failed identity, wrong data, unexpected status, incomplete workflow, endpoint or aggregate p95 at least 300 ms, SQL p95 above 100 ms, outstanding checkout, lock waiter at the sample, high stage CPU or scheduling delay over five seconds blocks progression. Some checks are at the end of a bounded stage. Gateway checks every 50 operations. These are test controls only. They do not control any clinical decision.
