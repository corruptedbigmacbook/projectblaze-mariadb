FROM mariadb:11.8.10

RUN apt-get update \
    && apt-get install -y --no-install-recommends mariadb-plugin-duckdb \
    && rm -rf /var/lib/apt/lists/*