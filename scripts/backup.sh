#!/usr/bin/env bash
# ClaimBridge backup script — designed for cron.
# Crontab: 0 2 * * * /home/claimbridge/scripts/backup.sh >> /var/log/claimbridge-backup.log 2>&1
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_DIR"

# Load env
set -a; . ./.env; set +a

# Backup retention
KEEP_DAYS="${BACKUP_KEEP_DAYS:-30}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
UPLOAD_S3="${BACKUP_UPLOAD_S3:-false}"

ARGS="--output-dir $BACKUP_DIR --keep-days $KEEP_DAYS"
if [ "$UPLOAD_S3" = "true" ]; then
  ARGS="$ARGS --upload-s3"
fi

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Starting ClaimBridge backup"
python manage.py backup_data $ARGS
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Backup complete"

# Verify backup integrity (newest file must be > 1KB)
NEWEST=$(ls -t "$BACKUP_DIR"/*_db.sql.gz 2>/dev/null | head -1)
if [ -z "$NEWEST" ]; then
  echo "ERROR: No DB backup file produced"
  exit 1
fi
SIZE=$(stat -c%s "$NEWEST")
if [ "$SIZE" -lt 1024 ]; then
  echo "ERROR: Backup file $NEWEST is only $SIZE bytes — likely failed"
  exit 1
fi
echo "OK: Backup $NEWEST is $SIZE bytes"
