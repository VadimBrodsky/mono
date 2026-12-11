#!/bin/sh
set -eu

export PGHOST="$SYMFONY__ENV__DATABASE_HOST"
export PGPORT="$SYMFONY__ENV__DATABASE_PORT"
export PGDATABASE="$SYMFONY__ENV__DATABASE_NAME"
export PGUSER="$SYMFONY__ENV__DATABASE_USER"
export PGCONNECT_TIMEOUT=10

# The marker survives a failed init container so Doctrine can resume its
# migrations and a retry can finish setting up the fresh database.
state=$(psql -XAt -v ON_ERROR_STOP=1 <<'SQL'
SELECT CASE
    WHEN to_regclass('public.homelab_wallabag_bootstrap') IS NOT NULL THEN 'pending'
    WHEN to_regclass('public.wallabag_user') IS NOT NULL THEN 'installed'
    WHEN EXISTS (SELECT FROM pg_class WHERE relnamespace = 'public'::regnamespace) THEN 'unexpected'
    ELSE 'empty'
END;
SQL
)

case "$state" in
    installed) exit 0 ;;
    pending) ;;
    empty) psql -X -v ON_ERROR_STOP=1 -c 'CREATE TABLE public.homelab_wallabag_bootstrap ()' ;;
    *) echo 'Refusing to initialize a nonempty Wallabag database' >&2; exit 1 ;;
esac

# The image provisions its config and runs Doctrine as nobody, but does not run
# wallabag:install (which would create a default admin and reset settings).
/entrypoint.sh migrate

# On PostgreSQL 18, the 2.6.17 migrations create the settings/rules tables
# but omit the ignore-origin rules and disagree with a few installer defaults.
# Seed the tagged installer defaults only for the fresh database marked above.
psql -X -v ON_ERROR_STOP=1 <<'SQL'
BEGIN;
UPDATE public.wallabag_internal_setting AS setting
SET value = defaults.value
FROM (VALUES
    ('diaspora_url', 'https://diasporapod.com'),
    ('export_mobi', '0'),
    ('matomo_host', 'matomo.wallabag.org'),
    ('shaarli_url', 'https://myshaarli.com'),
    ('share_unmark', '1')
) AS defaults(name, value)
WHERE setting.name = defaults.name;

INSERT INTO public.wallabag_ignore_origin_instance_rule (rule)
SELECT defaults.rule
FROM (VALUES
    ($rule$host = "feedproxy.google.com"$rule$),
    ($rule$host = "feeds.reuters.com"$rule$),
    ($rule$_all ~ "https?://www\.lemonde\.fr/tiny.*"$rule$)
) AS defaults(rule)
WHERE NOT EXISTS (
    SELECT FROM public.wallabag_ignore_origin_instance_rule WHERE rule = defaults.rule
);

DROP TABLE public.homelab_wallabag_bootstrap;
COMMIT;
SQL
