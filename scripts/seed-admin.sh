#!/bin/bash
# ============================================================
# seed-admin.sh - Create the admin user AFTER migrations have run.
#
# On a fresh volume the docker-entrypoint-initdb.d seed skips (the `users`
# table does not exist until the backend runs Alembic migrations). Run this
# once the stack is healthy:
#
#   docker compose --env-file .env.production up -d
#   docker compose --env-file .env.production exec -T postgresql \
#     sh -c 'POSTGRES_ADMIN_PASSWORD="$POSTGRES_ADMIN_PASSWORD" /bin/sh /dev/stdin' < scripts/seed-admin.sh
#
# Idempotent: skips if admin@sro.app or username 'admin' already exists.
# ============================================================
set -e

if [ -z "$POSTGRES_ADMIN_PASSWORD" ]; then
  echo "ERROR: POSTGRES_ADMIN_PASSWORD is not set." >&2
  exit 1
fi
if [ ${#POSTGRES_ADMIN_PASSWORD} -lt 12 ]; then
  echo "ERROR: POSTGRES_ADMIN_PASSWORD must be at least 12 characters." >&2
  exit 1
fi

psql -v ON_ERROR_STOP=1 -v admin_password="$POSTGRES_ADMIN_PASSWORD" \
     --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-'EOSQL'
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- NOTE: psql does NOT interpolate :'var' inside DO $$ ... $$ blocks, so the
-- password hash is built in a plain INSERT ... SELECT (interpolation happens
-- before the dollar-quoted blocks only).
INSERT INTO users (id, email, username, password_hash, full_name, is_active, is_superuser, role, is_deleted, onboarding_completed, created_at)
SELECT gen_random_uuid(), 'admin@sro.app', 'admin',
       crypt(:'admin_password', gen_salt('bf', 12)),
       'System Administrator', true, true, 'admin', false, true, NOW()
WHERE NOT EXISTS (SELECT 1 FROM users WHERE email = 'admin@sro.app' OR username = 'admin');

UPDATE users
SET role = 'admin'
WHERE email = 'admin@sro.app' AND is_superuser = TRUE AND (role IS NULL OR role = 'teacher');
EOSQL
