SELECT
    p.pole_code,
    COUNT(*) AS reading_count,
    ROUND(AVG(r.battery_level), 2) AS avg_battery,
    ROUND(AVG(r.lamp_power_w), 2) AS avg_lamp_power_w,
    MAX(r.timestamp) AS latest_reading
FROM poles AS p
JOIN readings AS r
    ON p.id = r.pole_id
GROUP BY p.id, p.pole_code
ORDER BY p.pole_code;