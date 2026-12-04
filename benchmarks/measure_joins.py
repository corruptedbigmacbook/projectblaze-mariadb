
import os
import time
import statistics
import pymysql
import csv
from pathlib import Path

queries = {
    "Hybrid": """
        SELECT p.pole_code,
               COUNT(*) AS reading_count,
               ROUND(AVG(r.battery_level), 2) AS avg_battery,
               ROUND(AVG(r.lamp_power_w), 2) AS avg_power
        FROM poles AS p
        JOIN readings AS r ON p.id = r.pole_id
        GROUP BY p.id, p.pole_code
        ORDER BY p.pole_code
    """,

    "InnoDB only": """
        SELECT p.pole_code,
               COUNT(*) AS reading_count,
               ROUND(AVG(r.battery_level), 2) AS avg_battery,
               ROUND(AVG(r.lamp_power_w), 2) AS avg_power
        FROM poles AS p
        JOIN readings_innodb AS r ON p.id = r.pole_id
        GROUP BY p.id, p.pole_code
        ORDER BY p.pole_code
    """
}

times = {"Hybrid": [], "InnoDB only": []}
records = []
connection = pymysql.connect(
    host=os.getenv("BLAZE_DB_HOST", "127.0.0.1"),
    port=int(os.getenv("BLAZE_DB_PORT", "3307")),
    user=os.getenv("BLAZE_DB_USER", "blaze_sim"),
    password=os.environ["BLAZE_DB_PASSWORD"],
    database=os.getenv("BLAZE_DB_NAME", "blaze_lab"),
    cursorclass=pymysql.cursors.DictCursor,
)

try:
    with connection.cursor() as cursor:

        # Warm up both queries
        for query in queries.values():
            for _ in range(3):
                cursor.execute(query)
                cursor.fetchall()

        # Measure 30 runs per engine
        for i in range(30):
            order = (
    ("Hybrid", "InnoDB only")
    if i % 2 == 0
    else ("InnoDB only", "Hybrid")
)

            for engine in order:
                start = time.perf_counter()

                cursor.execute(queries[engine])
                cursor.fetchall()

                elapsed = (time.perf_counter() - start) * 1000
                times[engine].append(elapsed)
                records.append((i + 1, engine, elapsed))

    for engine, measurements in times.items():
        print(f"\n{engine}")
        print(f"Median: {statistics.median(measurements):.3f} ms")
        print(f"Mean:   {statistics.mean(measurements):.3f} ms")
        print(f"StdDev: {statistics.stdev(measurements):.3f} ms")

finally:
    connection.close()

results_dir = Path(__file__).resolve().parent / "results"
results_dir.mkdir(parents=True, exist_ok=True)

output = results_dir / f"{Path(__file__).stem}_raw.csv"

with output.open("w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["run", "engine", "elapsed_ms"])

    for run, engine, elapsed in records:
        writer.writerow([run, engine, f"{elapsed:.6f}"])

print(f"Raw measurements saved to {output}")