
import os
from datetime import datetime, timedelta
from random import Random

import pymysql

TOTAL = 900_000
BATCH_SIZE = 1_000

rng = Random(43)

connection = pymysql.connect(
    host=os.getenv("BLAZE_DB_HOST", "127.0.0.1"),
    port=int(os.getenv("BLAZE_DB_PORT", "3307")),
    user=os.getenv("BLAZE_DB_USER", "blaze_sim"),
    password=os.environ["BLAZE_DB_PASSWORD"],
    database=os.getenv("BLAZE_DB_NAME", "blaze_lab"),
    cursorclass=pymysql.cursors.DictCursor,
)

columns = """
    id, pole_id, timestamp, battery_level, led_status,
    battery_voltage_v, lamp_power_w, solar_input_w,
    ambient_light_lux, controller_temp_c
"""

# Two explicit statements: no user-controlled SQL identifiers.
duckdb_sql = """
INSERT INTO readings (
    id, pole_id, timestamp, battery_level, led_status,
    battery_voltage_v, lamp_power_w, solar_input_w,
    ambient_light_lux, controller_temp_c
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

innodb_sql = """
INSERT INTO readings_innodb (
    id, pole_id, timestamp, battery_level, led_status,
    battery_voltage_v, lamp_power_w, solar_input_w,
    ambient_light_lux, controller_temp_c
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT id FROM poles ORDER BY id")
        pole_ids = [row[0] for row in cursor.fetchall()]

        if not pole_ids:
            raise RuntimeError("No poles found")

        cursor.execute("SELECT COUNT(*), MAX(id) FROM readings")
        duck_count, duck_max = cursor.fetchone()

        cursor.execute(
            "SELECT COUNT(*), MAX(id) FROM readings_innodb"
        )
        inno_count, inno_max = cursor.fetchone()

        if duck_count != inno_count:
            raise RuntimeError(
                "Table counts differ. Synchronize before loading."
            )

        start_id = max(duck_max or 0, inno_max or 0) + 1

    start_time = datetime(2026, 2, 1)

    for offset in range(0, TOTAL, BATCH_SIZE):
        rows = []

        for i in range(min(BATCH_SIZE, TOTAL - offset)):
            n = offset + i
            pole_id = pole_ids[n % len(pole_ids)]
            timestamp = start_time + timedelta(
                seconds=(n // len(pole_ids)) * 5
            )

            battery = round(rng.uniform(30, 95), 2)
            led_on = timestamp.hour < 6 or timestamp.hour >= 18

            rows.append((
                start_id + n,
                pole_id,
                timestamp,
                battery,
                int(led_on),
                round(11.8 + battery * 0.013, 2),
                55.0 if led_on else 0.0,
                0.0 if led_on else round(rng.uniform(20, 100), 2),
                10.0 if led_on else 10000.0,
                round(rng.uniform(28, 42), 2),
            ))

        try:
            with connection.cursor() as cursor:
                cursor.executemany(duckdb_sql, rows)
                cursor.executemany(innodb_sql, rows)

            connection.commit()
        except Exception:
            connection.rollback()
            raise

        print(f"Inserted {offset + len(rows):,}/{TOTAL:,}")

finally:
    connection.close()
