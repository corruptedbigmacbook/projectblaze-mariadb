
# ProjectBlaze Experimental Findings

## Environment

- Database: MariaDB 11.8.10
- Storage engines: InnoDB and experimental DuckDB
- Container: Ubuntu 24.04, Docker on WSL
- MariaDB source revision: e1b4f63b099fad09649878e168f110a18253e68a

## Benchmark methodology

- Dataset sizes: 100,000 and 1,001,000 readings
- Identical readings stored in both engines
- Three warm-up executions per query
- Thirty measured executions per engine
- Alternating query order
- Timed using Python time.perf_counter()
- Median, mean and standard deviation reported

## Analytical aggregation

| Rows | DuckDB median | InnoDB median | Speedup |
|---|---:|---:|---:|
| 100,000 | 2.682 ms | 12.263 ms | 4.57x |
| 1,001,000 | 3.872 ms | 122.381 ms | 31.61x |

## Cross-engine JOIN

| Rows | Hybrid median | InnoDB-only median | Speedup |
|---|---:|---:|---:|
| 100,000 | 10.269 ms | 44.199 ms | 4.30x |
| 1,001,000 | 14.970 ms | 443.934 ms | 29.65x |

## Continuous ingestion

- Simulator writes a batch approximately every five seconds.
- Analytical queries continued executing while inserts occurred.
- The first fifteen reported samples showed visible data ages
  between 0.79 and 4.97 seconds.
- Full measurement data: benchmarks/results/live_freshness.csv

The measurement represents age of the latest visible reading,
not exact end-to-end commit-to-display latency.

## Transactions

Observed with explicit COMMIT:
- InnoDB inserted row persisted.
- DuckDB inserted row persisted.

Observed with ROLLBACK:
- Neither engine retained the rolled-back row.

An additional experiment found that a newly inserted DuckDB
row was not visible to a SELECT before COMMIT, whereas the
InnoDB row was visible.

These results do not prove crash-safe atomicity.

## Limitations

- Experimental DuckDB integration, not production validated.
- Results depend on our hardware, versions and configuration.
- InnoDB benchmark used a primary key and later a pole_id index.
- EXPLAIN showed a full scan for the all-poles JOIN even after
  adding the pole_id index.
- A periodic external-store freshness comparison was completed, showing 10.013 seconds of median additional staleness. A full separate-warehouse performance benchmark was not performed.
- Only a limited set of analytical queries was benchmarked.
- Query execution timing does not measure dashboard rendering.
```



## Separate Analytical Store Comparison

A standalone DuckDB database was populated by a periodic
data-transfer job reading from MariaDB.

- Synchronization interval: approximately 20 seconds
- Freshness samples: 30
- Sampling interval: 2 seconds
- Median additional staleness: 10.013 seconds
- Results: benchmarks/results/external_store_freshness.csv
- Reproduction: python benchmarks/measure_external_store.py

The result measures additional staleness relative to the
MariaDB source, not total dashboard latency.

The comparison uses a periodic batch-transfer architecture.
It does not establish that all external analytical systems
have this degree of lag.

