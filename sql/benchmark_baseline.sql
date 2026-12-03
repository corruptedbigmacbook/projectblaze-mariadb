CREATE TABLE IF NOT EXISTS readings_innodb (
    id BIGINT NOT NULL PRIMARY KEY,
    pole_id BIGINT NOT NULL,
    timestamp DATETIME(6) NOT NULL,

    battery_level DOUBLE NOT NULL,
    led_status BOOLEAN NOT NULL,

    battery_voltage_v DOUBLE NULL,
    lamp_power_w DOUBLE NULL,
    solar_input_w DOUBLE NULL,
    ambient_light_lux DOUBLE NULL,
    controller_temp_c DOUBLE NULL

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;