import os
import random
import time
from datetime import datetime, timezone

import pymysql


connection = pymysql.connect(
    host=os.getenv("BLAZE_DB_HOST", "127.0.0.1"),
    port=int(os.getenv("BLAZE_DB_PORT", "3307")),
    user=os.getenv("BLAZE_DB_USER", "blaze_sim"),
    password=os.environ["BLAZE_DB_PASSWORD"],
    database=os.getenv("BLAZE_DB_NAME", "blaze_lab"),
    cursorclass=pymysql.cursors.DictCursor,
)

with connection.cursor() as cursor:
    cursor.execute("SELECT id FROM poles ORDER BY id")
    pole_ids = [row["id"] for row in cursor.fetchall()]

battery_levels = {pole_id: 75.0 for pole_id in pole_ids}

try:
    while True:
        now = datetime.now(timezone.utc)
        daytime = 6 <= now.hour < 18
        timestamp = now.replace(tzinfo=None)

        readings = []

        for pole_id in pole_ids:
            lux = (
                random.uniform(5000, 35000)
                if daytime else random.uniform(0, 15)
            )

            led_on = lux < 30

            battery_levels[pole_id] = max(
                0.0,
                min(100.0, battery_levels[pole_id] +
                    (0.003 if daytime else -0.005))
            )

            battery = battery_levels[pole_id]

            readings.append((
                pole_id,
                timestamp,
                round(battery, 2),
                led_on,
                round(11.8 + battery * 0.013, 2),
                55.0 if led_on else 0.0,
                round(random.uniform(20, 100), 2) if daytime else 0.0,
                round(lux, 2),
                round(random.uniform(28, 42), 2),
            ))
        try:
            with connection.cursor() as cursor:
                cursor.executemany(
                """
                INSERT INTO readings (
                    pole_id, timestamp, battery_level, led_status,
                    battery_voltage_v, lamp_power_w, solar_input_w,
                    ambient_light_lux, controller_temp_c
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                readings,
            )
                cursor.executemany(
    """
    UPDATE poles
    SET last_seen_at = %s
    WHERE id = %s
    """,
    [(timestamp, pole_id) for pole_id in pole_ids],

)
                connection.commit()
        except Exception:
            connection.rollback()
            raise



        print(f"Inserted {len(readings)} readings at {now.isoformat()}")
        time.sleep(5)

except KeyboardInterrupt:
    print("Simulator stopped.")

finally:
    connection.close()