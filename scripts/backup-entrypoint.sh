#!/bin/sh
set -e

# Install cron if not already installed
if ! command -v crond &> /dev/null; then
  apk add --no-cache dcron
fi

# Create crontab from BACKUP_SCHEDULE environment variable
if [ -n "$BACKUP_SCHEDULE" ]; then
  echo "$BACKUP_SCHEDULE /backup.sh" > /etc/crontabs/root
  echo "Crontab set to: $BACKUP_SCHEDULE"
else
  echo "Warning: BACKUP_SCHEDULE not set, using default (daily at 2 AM)"
  echo "0 2 * * * /backup.sh" > /etc/crontabs/root
fi

# Start cron in foreground
crond -f
