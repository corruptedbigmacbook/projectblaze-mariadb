import os
import pymysql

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
        cursor.execute("""
            SELECT id, pole_id, timestamp,
                   battery_level, led_status,
                   battery_voltage_v, lamp_power_w,
                   solar_input_w, ambient_light_lux,
                   controller_temp_c
            FROM readings
            ORDER BY id
        """)

        rows = cursor.fetchall()

        print(f"Fetched {len(rows)} readings")

        cursor.executemany("""
            INSERT INTO readings_innodb (
                id, pole_id, timestamp,
                battery_level, led_status,
                battery_voltage_v, lamp_power_w,
                solar_input_w, ambient_light_lux,
                controller_temp_c
            )
            VALUES (%s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s)
        """, rows)

        connection.commit()

        print(f"Copied {len(rows)} readings into InnoDB")

finally:
    connection.close()