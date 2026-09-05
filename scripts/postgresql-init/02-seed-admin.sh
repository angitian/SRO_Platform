#!/bin/bash
# Seed Admin User and Default Plugin Settings for SRO App V2
#
# SECURITY: the admin password is NEVER hardcoded — it comes from the
# POSTGRES_ADMIN_PASSWORD environment variable (docker-compose guards it
# with :? so the stack refuses to start without it). The password is
# bcrypt-hashed at seed time via pgcrypto crypt()/gen_salt('bf', 12),
# which is compatible with the backend's bcrypt.checkpw.
set -e

if [ -z "$POSTGRES_ADMIN_PASSWORD" ]; then
  echo "ERROR: POSTGRES_ADMIN_PASSWORD is not set — cannot seed admin user." >&2
  exit 1
fi
if [ ${#POSTGRES_ADMIN_PASSWORD} -lt 12 ]; then
  echo "ERROR: POSTGRES_ADMIN_PASSWORD must be at least 12 characters." >&2
  exit 1
fi

# On a FRESH volume the `users` table does not exist yet — it is created by
# the backend's Alembic migrations AFTER this init phase. Seeding here would
# fail with "relation users does not exist" and abort initialization.
# Instead, skip gracefully; run scripts/seed-admin.sh after the backend is up.
if ! psql -tA --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
    -c "SELECT to_regclass('public.users') IS NOT NULL;" 2>/dev/null | grep -q 't'; then
  echo "users table not present yet - admin seed deferred to scripts/seed-admin.sh after first backend start"
  exit 0
fi

psql -v ON_ERROR_STOP=1 -v admin_password="$POSTGRES_ADMIN_PASSWORD" \
     --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-'EOSQL'
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Create admin user (bcrypt hash generated from POSTGRES_ADMIN_PASSWORD).
-- is_deleted is set explicitly (NOT NULL without default on existing volumes).
-- INSERT ... SELECT ... WHERE NOT EXISTS skips when the email OR username
-- already exists (e.g. a legacy admin from an older deployment).
-- NOTE: psql does NOT interpolate :'var' inside DO $$ blocks, so the hash is
-- built here (plain statement), not inside the plugin-settings DO block below.
INSERT INTO users (id, email, username, password_hash, full_name, is_active, is_superuser, role, is_deleted, onboarding_completed, created_at)
SELECT gen_random_uuid(), 'admin@sro.app', 'admin',
       crypt(:'admin_password', gen_salt('bf', 12)),
       'System Administrator', true, true, 'admin', false, true, NOW()
WHERE NOT EXISTS (SELECT 1 FROM users WHERE email = 'admin@sro.app' OR username = 'admin');

-- Safety backfill: ensure the seeded admin (and any pre-existing superuser
-- created before the role column existed) has role='admin'. The Alembic
-- migration add_rbac_school_mode does the same for existing DBs, but on a
-- fresh volume the seed runs first — this removes the ordering dependency.
UPDATE users
SET role = 'admin'
WHERE email = 'admin@sro.app' AND is_superuser = TRUE AND (role IS NULL OR role = 'teacher');

-- Get the admin user ID (for use in plugin settings)
DO $$
DECLARE
    admin_user_id UUID;
BEGIN
    SELECT id INTO admin_user_id FROM users WHERE email = 'admin@sro.app';

    -- Insert default plugin settings for KRU
    INSERT INTO user_plugin_settings (user_id, plugin_type, is_enabled, is_default, provider, model, base_url)
    VALUES (
        admin_user_id,
        'kru',
        true,
        true,
        'ollama',
        'llama3.2:3b',
        'http://host.docker.internal:11434'
    ) ON CONFLICT (user_id, plugin_type) DO NOTHING;

    -- Insert default plugin settings for Paper
    INSERT INTO user_plugin_settings (user_id, plugin_type, is_enabled, is_default, provider, model, base_url)
    VALUES (
        admin_user_id,
        'paper',
        true,
        false,
        'ollama',
        'llama3.2:3b',
        'http://host.docker.internal:11434'
    ) ON CONFLICT (user_id, plugin_type) DO NOTHING;

    RAISE NOTICE 'Admin user and plugin settings seeded successfully';
END $$;
EOSQL
