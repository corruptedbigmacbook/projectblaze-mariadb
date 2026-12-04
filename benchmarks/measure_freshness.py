
import os
import csv
import time
import statistics
from pathlib import Path
from datetime import datetime, timezone

import pymysql

SAMPLES = 30
INTERVAL = 2

query = Path("sql/live_metrics.sql").read_text(
    encoding="utf-8"
)

connection = pymysql.connect(
    host=os.getenv("BLAZE_DB_HOST", "127.0.0.1"),
    port=int(os.getenv("BLAZE_DB_PORT", "3307")),
    user=os.getenv("BLAZE_DB_USER", "blaze_sim"),
    password=os.environ["BLAZE_DB_PASSWORD"],
    database=os.getenv("BLAZE_DB_NAME", "blaze_lab"),
    cursorclass=pymysql.cursors.DictCursor,
)

measurements = []

try:
    with connection.cursor() as cursor:
        for i in range(SAMPLES):
            start = time.perf_counter()

            cursor.execute(query)
            rows = cursor.fetchall()

            query_ms = (time.perf_counter() - start) * 1000

            latest = max(
                row["latest_reading"] for row in rows
            )

            now = datetime.now(timezone.utc)
            latest_utc = latest.replace(tzinfo=timezone.utc)

            age_seconds = (now - latest_utc).total_seconds()
            total_readings = sum(
                row["reading_count"] for row in rows
            )

            measurements.append({
                "sample": i + 1,
                "time_utc": now.isoformat(),
                "latest_reading_utc": latest_utc.isoformat(),
                "data_age_seconds": age_seconds,
                "query_ms": query_ms,
                "total_readings": total_readings,
            })

            print(
                f"Sample {i + 1}: "
                f"age={age_seconds:.2f}s, "
                f"query={query_ms:.2f}ms, "
                f"readings={total_readings}"
            )

            if i < SAMPLES - 1:
                time.sleep(INTERVAL)

finally:
    connection.close()

output = Path("benchmarks/results/live_freshness.csv")
output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", newline="") as file:
    writer = csv.DictWriter(
        file, fieldnames=measurements[0].keys()
    )
    writer.writeheader()
    writer.writerows(measurements)

ages = [m["data_age_seconds"] for m in measurements]
latencies = [m["query_ms"] for m in measurements]

print("\nResults")
print(f"Median data age: {statistics.median(ages):.2f}s")
print(f"Maximum data age: {max(ages):.2f}s")
print(f"Median query latency: {statistics.median(latencies):.2f}ms")
print(f"Saved to: {output}")

if len({m["total_readings"] for m in measurements}) == 1:
    print("WARNING: Reading count did not increase.")
