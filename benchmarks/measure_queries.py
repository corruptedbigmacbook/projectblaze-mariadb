
import os
import time
import statistics
import pymysql

queries = {
    "DuckDB": """
        SELECT pole_id, COUNT(*),
               ROUND(AVG(battery_level), 2),
               ROUND(AVG(lamp_power_w), 2)
        FROM readings
        GROUP BY pole_id
        ORDER BY pole_id
    """,
    "InnoDB": """
        SELECT pole_id, COUNT(*),
               ROUND(AVG(battery_level), 2),
               ROUND(AVG(lamp_power_w), 2)
        FROM readings_innodb
        GROUP BY pole_id
        ORDER BY pole_id
    """
}

times = {"DuckDB": [], "InnoDB": []}

connection = pymysql.connect(
    host="127.0.0.1",
    port=3307,
    user="blaze_sim",
    password=os.environ["BLAZE_DB_PASSWORD"],
    database="blaze_lab",
    autocommit=True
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
                ("DuckDB", "InnoDB")
                if i % 2 == 0
                else ("InnoDB", "DuckDB")
            )

            for engine in order:
                start = time.perf_counter()

                cursor.execute(queries[engine])
                cursor.fetchall()

                elapsed = (time.perf_counter() - start) * 1000
                times[engine].append(elapsed)

    for engine, measurements in times.items():
        print(f"\n{engine}")
        print(f"Median: {statistics.median(measurements):.3f} ms")
        print(f"Mean:   {statistics.mean(measurements):.3f} ms")
        print(f"StdDev: {statistics.stdev(measurements):.3f} ms")

finally:
    connection.close()
