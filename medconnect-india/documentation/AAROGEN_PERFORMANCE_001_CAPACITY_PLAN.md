# PERFORMANCE-001 | Capacity decisions

**Estimated planning envelopes only. No approved production profile.** A patient fixture is a database row. A registered account, a daily active user and a simultaneous active session are different measures. No active-user conversion factor has been measured. The largest populated fixture had 1,000 patient records. The largest passing paced stage had ten concurrent readers. At 25 readers p95 breached the budget. No testing established write-heavy capacity.

|Profile|Provisional initial resources|Purpose and condition|
|---|---|---|
|Local|Current 6-core, 8-thread host, 7.65 GiB usable RAM, SSD on D|Run one expensive tool at a time. Avoid emulator and browser pressure during measurements.|
|Synthetic demo|4 vCPU, 8 GiB RAM, 50 GiB SSD plus test packages|One API worker and synthetic adapters. Check headroom before demonstration.|
|Isolated staging|8 vCPU, 16–32 GiB RAM, 100 GiB SSD for test data, independent load client|Monitor PostgreSQL and application separately, include TLS, worker and storage metrics.|
|Candidate production|Unapproved sizing trial with separate app and database resource budgets, initially 4–8 vCPU and 16 GiB for each|Validate restoration, availability, residency, key management, monitoring and clinical authorization first.|

The tier-one seed grew by about 15.2 MiB excluding document bodies. Do not apply that ratio to encrypted PDF capacity. Model daily retained objects × measured encrypted size × versions × retention, then add replication, lifecycle and recovery headroom. Reserve space for WAL, maintenance, index growth and separately protected backups. Budget at least two full backup copies plus change history for a restore trial. Verify backup size and restore time in staging. Model peak bandwidth from concurrent downloads × measured bytes / acceptable duration plus protocol overhead. A 60-item response was 32,571 bytes locally. The encrypted test object was 1,049,896 bytes.

|Hypothetical registered scale|Next sizing experiment|
|---|---|
|1,000|Recreate observed active mix, retest 10 and 25 and extend endurance after passing.|
|10,000|Tier 2 with 500 doctors, 50 labs, 100k bookings and metadata. Review lab scan and query plans.|
|100,000|Tier 3 only after lower tiers, 1k doctors, 100 labs and 1M bookings and metadata. Include backup and maintenance overlap.|
|1,000,000|Collect real approved aggregate workload ratios first. Simulate hot branches and long histories, measure storage, restoration and bottlenecks before redesign.|

Use measured pool occupancy and wait time to size the existing deployment. Reserve connections for workers, maintenance and operational access. Keep current Nginx authentication and API rate limits. The in-process load test did not test those limits. Start with bounded worker concurrency, observe retries and oldest job age, and add consumers only when queue delay and downstream capacity justify them. No orchestration, sharding or external infrastructure was deployed.
