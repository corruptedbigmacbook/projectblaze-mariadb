-- ProjectBlaze: Cross-engine transaction experiment
-- Run only against the dedicated blaze_lab database.

-- Reset experiment-only tables.
DROP TABLE IF EXISTS txn_innodb_probe;
DROP TABLE IF EXISTS txn_duckdb_probe;

CREATE TABLE txn_innodb_probe (
    id INT NOT NULL PRIMARY KEY,
    note VARCHAR(32)
) ENGINE=InnoDB;

CREATE TABLE txn_duckdb_probe (
    id INT NOT NULL PRIMARY KEY,
    note VARCHAR(32)
) ENGINE=DuckDB DEFAULT CHARSET=utf8mb4;


-- Experiment 1: COMMIT
START TRANSACTION;

INSERT INTO txn_innodb_probe
VALUES (101, 'commit-test');

INSERT INTO txn_duckdb_probe
VALUES (101, 'commit-test');

-- Observe visibility before commit.
SELECT COUNT(*) AS innodb_before_commit
FROM txn_innodb_probe;

SELECT COUNT(*) AS duckdb_before_commit
FROM txn_duckdb_probe;

COMMIT;

SELECT COUNT(*) AS innodb_after_commit
FROM txn_innodb_probe;

SELECT COUNT(*) AS duckdb_after_commit
FROM txn_duckdb_probe;


-- Experiment 2: ROLLBACK
START TRANSACTION;

INSERT INTO txn_innodb_probe
VALUES (102, 'rollback-test');

INSERT INTO txn_duckdb_probe
VALUES (102, 'rollback-test');

ROLLBACK;

SELECT COUNT(*) AS innodb_rolled_back
FROM txn_innodb_probe WHERE id = 102;

SELECT COUNT(*) AS duckdb_rolled_back
FROM txn_duckdb_probe WHERE id = 102;