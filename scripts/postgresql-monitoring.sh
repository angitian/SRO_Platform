#!/bin/sh

# PostgreSQL Monitoring Script

set -e

# Configuration
POSTGRES_HOST=${POSTGRES_HOST:-localhost}
POSTGRES_PORT=${POSTGRES_PORT:-5432}
POSTGRES_USER=${POSTGRES_USER:-postgres}
POSTGRES_PASSWORD=${POSTGRES_PASSWORD:?POSTGRES_PASSWORD environment variable is required}
POSTGRES_DB=${POSTGRES_DB:-sro_app}
ALERT_WEBHOOK=${ALERT_WEBHOOK:-}

# Function to send alert
send_alert() {
    local message=$1
    if [ -n "$ALERT_WEBHOOK" ]; then
        curl -X POST -H 'Content-Type: application/json' \
            -d "{\"text\": \"$message\"}" \
            "$ALERT_WEBHOOK"
    fi
    echo "ALERT: $message"
}

# Check PostgreSQL connection
check_connection() {
    PGPASSWORD=$POSTGRES_PASSWORD pg_isready -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER
    if [ $? -ne 0 ]; then
        send_alert "PostgreSQL connection failed on $POSTGRES_HOST:$POSTGRES_PORT"
        return 1
    fi
    echo "PostgreSQL connection: OK"
    return 0
}

# Check active connections
check_connections() {
    local active_connections=$(PGPASSWORD=$POSTGRES_PASSWORD psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -t -c "SELECT COUNT(*) FROM pg_stat_activity WHERE datname = '$POSTGRES_DB' AND state = 'active';" | tr -d ' ')
    
    echo "Active connections: $active_connections"
    
    if [ "$active_connections" -gt 150 ]; then
        send_alert "High number of active connections: $active_connections"
    fi
}

# Check database size
check_database_size() {
    local db_size=$(PGPASSWORD=$POSTGRES_PASSWORD psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -t -c "SELECT pg_size_pretty(pg_database_size('$POSTGRES_DB'));" | tr -d ' ')
    echo "Database size: $db_size"
}

# Check slow queries
check_slow_queries() {
    local slow_queries=$(PGPASSWORD=$POSTGRES_PASSWORD psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -t -c "SELECT COUNT(*) FROM pg_stat_statements WHERE mean_exec_time > 1000;" | tr -d ' ')
    
    echo "Slow queries (>1s): $slow_queries"
    
    if [ "$slow_queries" -gt 10 ]; then
        send_alert "High number of slow queries: $slow_queries"
    fi
}

# Check replication lag (if using replication)
check_replication_lag() {
    local replication_lag=$(PGPASSWORD=$POSTGRES_PASSWORD psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -t -c "SELECT CASE WHEN pg_is_in_recovery() THEN pg_last_xact_replay_timestamp() ELSE NULL END;" 2>/dev/null | tr -d ' ')
    
    if [ -n "$replication_lag" ]; then
        echo "Replication lag: $replication_lag"
    fi
}

# Main monitoring loop
echo "Starting PostgreSQL monitoring at $(date)"

check_connection
check_connections
check_database_size
check_slow_queries
check_replication_lag

echo "Monitoring completed at $(date)"
