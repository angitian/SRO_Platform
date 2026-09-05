-- PostgreSQL Initialization Script
-- This script runs when the database is first created

-- Create extensions if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Create custom function for connection monitoring.
-- NOTE: `datname` is exposed so the postgresql_monitoring view below can
-- filter by current_database() (the view previously referenced a column the
-- function never returned - broke every fresh-volume init).
CREATE OR REPLACE FUNCTION pg_stat_activity()
RETURNS TABLE(
    datname name,
    pid integer,
    usename name,
    application_name text,
    client_addr text,
    state text,
    query_start timestamp with time zone,
    state_change timestamp with time zone,
    query text
) AS $$
    SELECT
        pg_stat_activity.datname,
        pg_stat_activity.pid,
        pg_stat_activity.usename,
        pg_stat_activity.application_name,
        pg_stat_activity.client_addr::text,
        pg_stat_activity.state,
        pg_stat_activity.query_start,
        pg_stat_activity.state_change,
        pg_stat_activity.query
    FROM pg_stat_activity
    WHERE pg_stat_activity.datname = current_database()
$$ LANGUAGE SQL SECURITY DEFINER;

-- Grant necessary permissions (guard: the 'postgres' role does not exist when
-- POSTGRES_USER is customized, e.g. sro_user on a fresh volume)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'postgres') THEN
        EXECUTE 'GRANT EXECUTE ON FUNCTION pg_stat_activity() TO postgres';
    END IF;
END $$;

-- Create monitoring view
CREATE OR REPLACE VIEW postgresql_monitoring AS
SELECT
    COUNT(*) as total_connections,
    COUNT(*) FILTER (WHERE state = 'active') as active_connections,
    COUNT(*) FILTER (WHERE state = 'idle') as idle_connections,
    COUNT(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction
FROM pg_stat_activity()
WHERE datname = current_database();

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'PostgreSQL database initialized successfully';
END $$;
