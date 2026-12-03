
import csv
import os
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pymysql

output = Path("benchmarks/results")
output.mkdir(parents=True, exist_ok=True)

source = pymysql.connect(
    host=os.getenv("BLAZE_DB_HOST", "127.0.0.1"),
    port=int(os.getenv("BLAZE_DB_PORT", "3307")),
    user=os.getenv("BLAZE_DB_USER", "blaze_sim"),
    password=os.environ["BLAZE_DB_PASSWORD"],
    database=os.getenv("BLAZE_DB_NAME", "blaze_lab"),
    cursorclass=pymysql.cursors.DictCursor,
    autocommit=True,
)

warehouse = duckdb.connect(str(output / "external_store.duckdb"))

warehouse.execute("""
    CREATE OR REPLACE TABLE readings_copy (
        reading_id BIGINT,
        reading_time TIMESTAMP,
        battery_level DOUBLE,
        lamp_power_w DOUBLE
    )
""")


def copy_rows(rows):
    if rows:
        warehouse.executemany(
            "INSERT INTO readings_copy VALUES (?, ?, ?, ?)",
            [
                (r["id"], r["timestamp"],
                 r["battery_level"], r["lamp_power_w"])
                for r in rows
            ],
        )


samples = []

try:
    with source.cursor() as cursor:
        # Seed recent data, not the entire million-row history.
        cursor.execute("""
    SELECT id, timestamp, battery_level, lamp_power_w
    FROM readings
    ORDER BY timestamp DESC, id DESC
    LIMIT 100
""")
        initial = cursor.fetchall()

        if not initial:
            raise RuntimeError("No readings found.")

        copy_rows(initial)

        last_timestamp, last_id = max(
    (row["timestamp"], row["id"])
    for row in initial
)
        for i in range(30):
            transferred = 0
            sync_ms = None

            # Transfer new data approximately every 20 seconds.
            if i > 0 and i % 10 == 0:
                start = time.perf_counter()

                cursor.execute("""
    SELECT id, timestamp, battery_level, lamp_power_w
    FROM readings
    WHERE timestamp > %s
       OR (timestamp = %s AND id > %s)
    ORDER BY timestamp, id
""", (last_timestamp, last_timestamp, last_id))

                fresh = cursor.fetchall()
                copy_rows(fresh)

                if fresh:
                    last_timestamp, last_id = max(
        (row["timestamp"], row["id"])
        for row in fresh
    )
                transferred = len(fresh)
                sync_ms = round(
                    (time.perf_counter() - start) * 1000, 3
                )

            cursor.execute(
                "SELECT MAX(timestamp) AS latest FROM readings"
            )
            source_latest = cursor.fetchone()["latest"]

            external_latest = warehouse.execute(
                "SELECT MAX(reading_time) FROM readings_copy"
            ).fetchone()[0]

            now = datetime.now(timezone.utc).replace(tzinfo=None)

            source_age = (now - source_latest).total_seconds()
            external_age = (now - external_latest).total_seconds()
            extra_lag = external_age - source_age

            samples.append({
                "sample": i + 1,
                "source_age_sec": round(source_age, 3),
                "external_age_sec": round(external_age, 3),
                "extra_staleness_sec": round(extra_lag, 3),
                "rows_transferred": transferred,
                "sync_ms": sync_ms,
            })

            print(
                f"{i+1:02d}: source={source_age:.2f}s "
                f"external={external_age:.2f}s "
                f"extra_lag={extra_lag:.2f}s "
                f"transferred={transferred}"
            )

            if i < 29:
                time.sleep(2)
finally:
    source.close()
    warehouse.close()

csv_path = output / "external_store_freshness.csv"

with csv_path.open("w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=samples[0].keys())
    writer.writeheader()
    writer.writerows(samples)

median_lag = statistics.median(
    row["extra_staleness_sec"] for row in samples
)

print(f"Results saved: {csv_path}")
print(f"Median additional staleness: {median_lag:.3f}s")
