#!/bin/sh
set -eu

export PGHOST="$SYMFONY__ENV__DATABASE_HOST"
export PGPORT="$SYMFONY__ENV__DATABASE_PORT"
export PGDATABASE="$SYMFONY__ENV__DATABASE_NAME"
export PGUSER="$SYMFONY__ENV__DATABASE_USER"
export PGCONNECT_TIMEOUT=10

# Production must use the restored database.  Do not migrate or create any
# database objects here: the app is allowed to start only after the restore
# includes Wallabag's core schema and Doctrine's recorded migrations.
schema_state=$(psql -XAt -v ON_ERROR_STOP=1 <<'SQL'
SELECT CASE
    WHEN to_regclass('public.wallabag_user') IS NULL
      OR to_regclass('public.wallabag_entry') IS NULL
      OR to_regclass('public.wallabag_internal_setting') IS NULL
      OR to_regclass('public.migration_versions') IS NULL
      THEN 'missing'
    ELSE 'ready'
END;
SQL
)

case "$schema_state" in
    missing)
        echo 'Refusing to start: restored Wallabag schema is incomplete' >&2
        exit 1
        ;;
    ready) ;;
    *) echo "Refusing to start: unexpected schema check result: $schema_state" >&2; exit 1 ;;
esac

migration_count=$(psql -XAt -v ON_ERROR_STOP=1 \
    -c 'SELECT count(*) FROM public.migration_versions;')

if [ "$migration_count" -eq 0 ]; then
    echo 'Refusing to start: restored Wallabag migrations are missing' >&2
    exit 1
fi
