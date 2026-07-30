#!/usr/bin/env python
"""
Automated Database Backup Utility for SRO Platform V2
Creates timestamped backups of SQLite or PostgreSQL database before schema migrations.
"""

import os
import sys
import shutil
from datetime import datetime

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config.settings import settings

def backup_database():
    """Create timestamped backup of current active database."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = os.path.join(os.path.dirname(__file__), "..", "backups")
    os.makedirs(backup_dir, exist_ok=True)

    db_url = settings.database_url
    print(f"Active Database URL: {db_url}")

    if "sqlite" in db_url.lower():
        # Extract SQLite file path
        # e.g., sqlite+aiosqlite:///./test.db or sqlite:///./sro_platform.db
        db_path = db_url.split("///")[-1]
        db_abs_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", db_path))

        if not os.path.exists(db_abs_path):
            print(f"Warning: SQLite database file not found at {db_abs_path}")
            return False

        backup_filename = f"sqlite_backup_{timestamp}_{os.path.basename(db_abs_path)}"
        backup_path = os.path.join(backup_dir, backup_filename)

        shutil.copy2(db_abs_path, backup_path)
        print(f"[SUCCESS] SQLite Database Backup Created Successfully: {backup_path}")
        return True
    else:
        # PostgreSQL Backup via pg_dump
        backup_filename = f"pg_backup_{timestamp}_{settings.database_name}.sql"
        backup_path = os.path.join(backup_dir, backup_filename)
        cmd = f"pg_dump -h {settings.database_host} -p {settings.database_port} -U {settings.database_user} -d {settings.database_name} -F c -b -v -f \"{backup_path}\""
        print(f"Running PostgreSQL Backup Command: {cmd}")
        ret = os.system(cmd)
        if ret == 0:
            print(f"[SUCCESS] PostgreSQL Database Backup Created Successfully: {backup_path}")
            return True
        else:
            print("[ERROR] PostgreSQL Backup failed with exit code:", ret)
            return False

if __name__ == "__main__":
    backup_database()
