#!/bin/sh

# PostgreSQL Backup Script

set -e

# Configuration
POSTGRES_HOST=${POSTGRES_HOST:-postgresql}
POSTGRES_PORT=${POSTGRES_PORT:-5432}
POSTGRES_USER=${POSTGRES_USER:-postgres}
POSTGRES_PASSWORD=${POSTGRES_PASSWORD:?"POSTGRES_PASSWORD variable must be set"}
POSTGRES_DB=${POSTGRES_DB:-sro_app}
BACKUP_DIR=${BACKUP_DIR:-/backups}
BACKUP_RETENTION_DAYS=${BACKUP_RETENTION_DAYS:-7}
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/${POSTGRES_DB}_backup_${TIMESTAMP}.sql.gz"

# Create backup directory if it doesn't exist
mkdir -p "$BACKUP_DIR"

# Perform backup
echo "Starting PostgreSQL backup at $(date)"
PGPASSWORD=$POSTGRES_PASSWORD pg_dump -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB | gzip > "$BACKUP_FILE"

echo "Backup completed: $BACKUP_FILE"

# Remove old backups
find "$BACKUP_DIR" -name "${POSTGRES_DB}_backup_*.sql.gz" -type f -mtime +$BACKUP_RETENTION_DAYS -delete

echo "Old backups removed (older than $BACKUP_RETENTION_DAYS days)"
echo "Backup process completed at $(date)"
