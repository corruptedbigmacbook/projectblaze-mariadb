A project for area 20, "An application that proves the two-engine pattern" for the [MariaDB student database projects, 2026-09](https://mariadb.org/bachelor_hackathon_2026-09/).

# ProjectBlaze — Two-Engine Streetlight Telemetry

ProjectBlaze demonstrates how MariaDB can use two storage engines in one server: **InnoDB for operational data** and **DuckDB for analytical telemetry**.

A Python simulator continuously generates streetlight readings. A Django dashboard retrieves live aggregates using SQL that joins tables belonging to both engines.

The project measures query performance, data freshness, transaction behavior, and the cost of copying telemetry to a separate analytical database.

## Architecture

```text
Python telemetry simulator
          |
          v
   MariaDB 11.8.10
   +----------------------------+
   | InnoDB                     |
   |   locations                |
   |   poles                    |
   |                            |
   | DuckDB                     |
   |   readings                 |
   +----------------------------+
          |
          | Cross-engine SQL JOIN
          v
    Django JSON API
          |
          v
    Live web dashboard
```

The application also includes an InnoDB-only comparison table and an experiment using a standalone DuckDB database populated through periodic transfers.

### Dual-engine write workflow

Every telemetry batch performs two database operations using the same MariaDB connection and transaction:

1. Inserts generated streetlight readings into the DuckDB-backed `readings` table.
2. Updates `last_seen_at` for the corresponding poles in the InnoDB-backed `poles` table.

Both operations are followed by one transaction commit. The simulator attempts a rollback if a database operation fails.

In the verified experiment, all three poles had identical `last_seen_at` and latest-reading timestamps across the two engines.

This demonstrates normal successful write behavior across the two storage engines, but does not establish crash-safe cross-engine atomicity.

## Application Screenshots

### Live telemetry dashboard

![ProjectBlaze dashboard](docs/screenshots/dashboard.png)

### MariaDB storage engines

![InnoDB and DuckDB engines](docs/screenshots/mariadb-engines.png)

## Why two engines?

InnoDB is used for streetlight locations and pole records because these are operational entities with relationships, foreign keys, and transactional requirements.

DuckDB is used for large analytical telemetry datasets because its column-oriented execution is well suited to aggregation workloads.

The two engines share the MariaDB server and SQL interface. This allows application queries to combine operational metadata and analytical measurements without operating a separate data warehouse.

## Requirements

- Linux x86-64 environment
- MariaDB 11.8 with the DuckDB storage-engine plugin
- Python and packages from `requirements.txt`
- Docker or a local MariaDB installation
- A web browser for the dashboard

Tested environment:

| Component | Version / environment |
|---|---|
| MariaDB | 11.8.10 |
| MariaDB source revision | `e1b4f63b099fad09649878e168f110a18253e68a` |
| Container operating system | Ubuntu 24.04 |
| Development environment | Ubuntu on WSL |
| Database engines | InnoDB, DuckDB |



## Quick Start — Docker Compose (Recommended)

ProjectBlaze provides a Docker Compose setup that recreates the MariaDB database with InnoDB and the DuckDB storage-engine plugin.

The setup was verified on Ubuntu under WSL using MariaDB 11.8.10.

### 1. Configure the environment

```bash
cp .env.example .env
```

Edit `.env` and set your database password, MariaDB root password and Django secret key.

The default database port is `3307`. Change `BLAZE_DB_PORT` if that port is occupied.

### 2. Start MariaDB

```bash
sudo docker compose up --build -d
```

On first initialization, Docker Compose creates the MariaDB database, imports `sql/schema.sql`, and runs `sql/seed.sql`.

The schema includes InnoDB operational tables and DuckDB analytical tables.

### 3. Verify both engines

```bash
sudo docker compose exec db mariadb -u root -p blaze_lab
```

Enter the root password configured in `.env`.

Execute:

```sql
SELECT VERSION();
SHOW ENGINES;
SHOW TABLES;
SELECT COUNT(*) FROM poles;
```

The expected result is MariaDB 11.8.10, DuckDB support enabled, four application tables, and three demonstration poles.

### 4. Install Python dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Load the environment variables:

```bash
set -a
source .env
set +a
```

### 5. Run the application

In one terminal:

```bash
python simulator/generator.py
```

In a second terminal, with the same environment variables loaded:

```bash
python manage.py runserver 8001
```

Open http://127.0.0.1:8001/ to watch the telemetry dashboard update.

### 6. Run tests

```bash
python manage.py test dashboard
RUN_MARIADB_TESTS=1 python manage.py test dashboard
```

The integration test executes the real cross-engine analytical query.

### Verified reproduction

This process was tested against a fresh Docker Compose database. The container successfully loaded the DuckDB engine, initialized all four tables, received simulated telemetry, and passed the MariaDB integration test.

Docker Compose uses a persistent database volume. Initialization SQL scripts run on first initialization of an empty database, not on every container restart.

The original performance benchmarks were conducted using a separately source-built MariaDB environment. The Docker Compose installation is a second, independently tested setup, not an identical reproduction of that source build.


### Installing the DuckDB engine

DuckDB must be installed as a **MariaDB storage-engine plugin**. Installing the Python `duckdb` package alone does not provide `ENGINE=DuckDB` inside MariaDB.

Official instructions: [MariaDB DuckDB Storage Engine](https://mariadb.com/docs/server/server-usage/storage-engines/duckdb-storage-engine).

The project was developed using a source-built MariaDB server. To reproduce the source revision, use the MariaDB 11.8 branch and checkout the commit listed above.

The upstream `storage/duckdb/build.sh` helper can install build dependencies and build the plugin. Follow the official instructions to install and load the resulting plugin.

Verify that MariaDB recognizes both engines:

```sql
SELECT VERSION();
SHOW ENGINES;
SHOW STATUS LIKE 'Duckdb_version';
```

The `DUCKDB` entry in `SHOW ENGINES` must report `YES`.

The Docker container used during development is named `blaze-duckdb-lab`, with host port `3307` forwarded to MariaDB port `3306`. This name is a local convention, not a requirement.

## Install the Python application

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create a local configuration file from the example:

```bash
cp .env.example .env
```

Edit `.env` and configure the database connection and Django secret key. Never commit real passwords or secret keys.

Load its values into your shell:

```bash
set -a
source .env
set +a
```

The application uses a MariaDB database named `blaze_lab` and a database user named `blaze_sim` by default.

## Create and populate the database

Connect to MariaDB as an administrative user and create the database and application user. Grant the application user access to `blaze_lab`.

```sql
CREATE DATABASE blaze_lab CHARACTER SET utf8mb4;
```

From the project directory, import the schema:

```bash
mariadb blaze_lab < sql/schema.sql
```

Then import the synthetic demonstration locations and poles:

```bash
mariadb blaze_lab < sql/seed.sql
```

When MariaDB runs inside the existing development container, equivalent commands are:

```bash
sudo docker exec -i blaze-duckdb-lab \
  mariadb blaze_lab < sql/schema.sql

sudo docker exec -i blaze-duckdb-lab \
  mariadb blaze_lab < sql/seed.sql
```

The seed script creates three illustrative poles: `BLZ-001`, `BLZ-002`, and `BLZ-003`.

The schema and seed scripts were successfully tested against a separate fresh database, `blaze_repro_check`.

**Do not rerun the seed script against an already populated database.**

## Run the application

Open separate terminals from the project directory. Activate the Python environment and load the configuration in each terminal.

Start the telemetry simulator:

```bash
python simulator/generator.py
```

Start the Django application:

```bash
python manage.py runserver 8001
```

Visit:

**http://127.0.0.1:8001/**

The dashboard retrieves updated analytical metrics approximately every five seconds.

The SQL used to generate the dashboard metrics is available in `sql/live_metrics.sql`.

The corresponding JSON endpoint is:

`/api/live-metrics/`

## Database model

| Table | Engine | Responsibility |
|---|---|---|
| `locations` | InnoDB | Streetlight location metadata |
| `poles` | InnoDB | Pole identity, location, status and position |
| `readings` | DuckDB | Continuously generated telemetry |
| `readings_innodb` | InnoDB | Analytical performance baseline |

Full definitions are provided in `sql/schema.sql`.

## Benchmark methodology

The project evaluates equivalent analytical workloads against DuckDB and InnoDB.

Measurements used:

- Approximately 100,000 and 1,001,000 reading datasets
- Three warm-up executions per query
- Thirty timed executions per engine
- Alternating engine query order
- Python's `time.perf_counter()` for timing
- Median, mean and standard deviation

These are measurements from the test environment, not general performance guarantees.


### Analytical aggregation benchmark

The same aggregation workload was executed against
1,001,000 readings in each storage engine.

Three warm-up executions were followed by 30 timed
executions per engine.

| Engine | Median (ms) | Mean (ms) | Std. dev. (ms) |
|---|---:|---:|---:|
| DuckDB | 3.858 | 4.027 | 0.979 |
| InnoDB | 111.573 | 112.219 | 3.970 |

**Median speedup: 28.92x**

Raw measurements:
`benchmarks/results/measure_queries_raw.csv`

### Cross-engine JOIN benchmark

The hybrid query joins InnoDB pole records with
DuckDB telemetry. The comparison query joins
InnoDB pole records with InnoDB telemetry.

| Architecture | Median (ms) | Mean (ms) | Std. dev. (ms) |
|---|---:|---:|---:|
| InnoDB + DuckDB | 14.401 | 14.826 | 1.899 |
| InnoDB only | 433.537 | 434.042 | 7.616 |

**Median speedup: 30.11x**

Raw measurements:
`benchmarks/results/measure_joins_raw.csv`

These results reflect the tested queries, dataset,
MariaDB version, execution plans, and hardware.
They do not establish that DuckDB is faster than
InnoDB for every workload.



## Data freshness

The simulator generates telemetry approximately every five seconds.

A 30-sample freshness experiment queried the latest visible telemetry while new readings were arriving.

Results are stored in:

`benchmarks/results/live_freshness.csv`

### Separate analytical store

A second experiment periodically transferred newly generated readings from MariaDB into a separate standalone DuckDB database.

| Measurement | Result |
|---|---:|
| Transfer interval | Approximately 20 seconds |
| Samples | 30 |
| Median additional staleness | 10.013 seconds |

Results are stored in:

`benchmarks/results/external_store_freshness.csv`

This measures additional staleness caused by the configured transfer schedule. It does not represent every external analytical architecture.

## Transaction experiments

`sql/rollback_test.sql` tests explicit transaction operations involving both engines.

Observed results:

| Operation | InnoDB | DuckDB |
|---|---|---|
| Committed insert | Persisted | Persisted |
| Rolled-back insert | Absent | Absent |

In a separate observation, a DuckDB insert was not visible inside the same transaction before commit, whereas the InnoDB insert was visible.

MariaDB's DuckDB plugin can buffer DML operations until commit, explaining this difference.

These observations verify the behavior of our tested transaction sequence. They do not prove crash-safe distributed atomicity.

## Testing

Run Django unit tests:

```bash
python manage.py test dashboard
```

Run the MariaDB integration tests when the database and plugin are available:

```bash
RUN_MARIADB_TESTS=1 python manage.py test dashboard
```

These tests verify the API response and execution of the real cross-engine metrics query.

## Project structure

```text
benchmarks/       Performance and freshness experiments
blaze/            Django project configuration
dashboard/        Dashboard API, views and tests
docs/             Experimental findings
simulator/        Continuous telemetry generator
sql/              Database schema, seed, queries and transaction test
templates/        Dashboard HTML templates
README.md         Project guide
requirements.txt  Python dependencies
.env.example      Example local configuration
```

## Limitations and lessons learned

- The DuckDB storage engine is a separately installed MariaDB plugin, so reproducing the environment is more involved than installing standard MariaDB alone.
- Some MariaDB functions are not compatible with DuckDB query pushdown. For example, `TIMESTAMPDIFF()` caused an error in the original analytical query.
- DuckDB primary-key declarations in this integration do not provide the same uniqueness enforcement as InnoDB.
- DuckDB's default DML buffering affects read-after-write visibility inside transactions.
- Benchmark results vary with data volume, query shape, optimizer choices, hardware and server configuration.
- The external-store comparison uses a periodic batch-transfer design rather than a production streaming architecture.
- The implementation is an educational demonstration, not a production-ready streetlight monitoring service.

## Conclusions

For this workload, storing operational records in InnoDB and analytical readings in DuckDB allowed one MariaDB server to serve both transactional and analytical purposes.

The hybrid approach substantially improved the measured aggregate-query performance over the tested InnoDB-only baseline. It also avoided the additional freshness delay introduced by our periodic external-copy job.

The trade-off is greater storage-engine complexity, plugin installation requirements, differing transaction visibility behavior, and SQL compatibility limitations.

The two-engine pattern is most attractive when an application needs frequent analytical queries over large datasets while retaining transactional operational records in the same SQL system.

## References

- [MariaDB Student Database Projects — Area 20](https://mariadb.org/bachelor_hackathon_2026-09/)
- [MariaDB DuckDB Storage Engine documentation](https://mariadb.com/docs/server/server-usage/storage-engines/duckdb-storage-engine)
- [MariaDB Server source](https://github.com/MariaDB/server)


## License

This project's original code is licensed under the MIT License.
See [LICENSE](LICENSE) for details.

Third-party software and assets retain their respective licenses.