-- ProjectBlaze demonstration seed data
-- Run against a fresh database after importing schema.sql.
-- All locations and coordinates below are illustrative.

START TRANSACTION;

INSERT INTO locations (CITY, street)
VALUES ('Accra', 'Demo Street');

SET @location_id = LAST_INSERT_ID();

INSERT INTO poles (
    pole_code,
    location_id,
    position,
    status,
    installed_at
)
VALUES
(
    'BLZ-001',
    @location_id,
    POINT(-0.1900, 5.5600),
    'online',
    UTC_TIMESTAMP(6)
),
(
    'BLZ-002',
    @location_id,
    POINT(-0.1880, 5.5610),
    'online',
    UTC_TIMESTAMP(6)
),
(
    'BLZ-003',
    @location_id,
    POINT(-0.1860, 5.5620),
    'online',
    UTC_TIMESTAMP(6)
);

COMMIT;