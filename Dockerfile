# Postgres 17 with a synthetic HCM malaria campaign already loaded (database "hcm"). Everything in it is made up.
# gen and load run on the build machine's platform; the final stage only copies PGDATA, so multi-arch builds need no emulation.
FROM --platform=$BUILDPLATFORM python:3.12-slim AS gen
ARG HOUSEHOLDS=42000
COPY gen.py /gen.py
RUN python3 /gen.py /data "$HOUSEHOLDS"

FROM --platform=$BUILDPLATFORM postgres:17 AS load
ENV PGDATA=/pgdata
COPY --from=gen /data /data
COPY schema.sql indexes.sql /init/
RUN set -eux; mkdir -p "$PGDATA"; chown postgres "$PGDATA"; \
    gosu postgres initdb -U postgres --auth-local=trust --auth-host=scram-sha-256 --encoding=UTF8 --locale=C.UTF-8; \
    echo "host all all all scram-sha-256" >> "$PGDATA/pg_hba.conf"; \
    echo "listen_addresses = '*'" >> "$PGDATA/postgresql.conf"; \
    gosu postgres pg_ctl -o "-c listen_addresses='' -c maintenance_work_mem=512MB" -w start; \
    psql -v ON_ERROR_STOP=1 -U postgres -c "CREATE DATABASE hcm"; \
    psql -v ON_ERROR_STOP=1 -U postgres -d hcm -f /init/schema.sql; \
    for f in /data/*.tsv; do t=$(basename "$f" .tsv); psql -v ON_ERROR_STOP=1 -U postgres -d hcm -c "\\copy $t FROM '$f'"; done; \
    psql -v ON_ERROR_STOP=1 -U postgres -d hcm -f /init/indexes.sql; \
    psql -v ON_ERROR_STOP=1 -U postgres -d hcm -c "ALTER USER postgres PASSWORD 'postgres'; CREATE ROLE hcm LOGIN PASSWORD 'hcm'; GRANT USAGE ON SCHEMA public TO hcm; GRANT SELECT ON ALL TABLES IN SCHEMA public TO hcm;"; \
    psql -U postgres -d hcm -c "VACUUM (FREEZE, ANALYZE)"; \
    gosu postgres pg_ctl -w stop -m fast; \
    mkdir /files; for f in /data/*.tsv; do gzip -c "$f" > /files/$(basename "$f").gz; done; cp /init/schema.sql /files/

FROM postgres:17
LABEL org.opencontainers.image.title="hcm-synthetic-db" \
      org.opencontainers.image.description="Postgres 17 preloaded with a synthetic HCM malaria (SMC) campaign: households, people, deliveries, stock, complaints. All data is made up." \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.source="https://github.com/KDwevedi/hcm-synthetic-db" \
      org.opencontainers.image.documentation="https://github.com/KDwevedi/hcm-synthetic-db#readme"
ENV PGDATA=/var/lib/postgresql/hcm-data
COPY --from=load --chown=postgres:postgres /pgdata /var/lib/postgresql/hcm-data
COPY --from=load /files /data
COPY README.md gen.py /data/
