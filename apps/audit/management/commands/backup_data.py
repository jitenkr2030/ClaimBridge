"""
Backup management command — automated database + media backup.

Usage:
  python manage.py backup_data [--upload-s3] [--keep-days=30]

Without --upload-s3, backups are written to ./backups/ directory.
With --upload-s3, backups are synced to S3 (requires USE_S3=True).

Recommended cron schedule:
  0 2 * * *  cd /app && python manage.py backup_data --upload-s3 --keep-days=30 >> /var/log/claimbridge-backup.log 2>&1
"""
import os
import sys
import subprocess
import shutil
import gzip
import logging
from datetime import datetime, timezone
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

log = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Backup PostgreSQL database + media files. Optionally upload to S3.'

    def add_arguments(self, parser):
        parser.add_argument('--upload-s3', action='store_true',
                            help='Sync backup to S3 bucket')
        parser.add_argument('--keep-days', type=int, default=30,
                            help='Days of local backups to keep (default: 30)')
        parser.add_argument('--output-dir', type=str, default='./backups',
                            help='Local backup directory (default: ./backups)')

    def handle(self, *args, **options):
        output_dir = Path(options['output_dir'])
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        backup_id = f'claimbridge_{timestamp}'

        self.stdout.write(self.style.SUCCESS(f'Starting backup {backup_id}'))

        # 1. Database backup
        db_backup_path = output_dir / f'{backup_id}_db.sql.gz'
        try:
            self._backup_database(db_backup_path)
            self.stdout.write(self.style.SUCCESS(f'  DB backup: {db_backup_path}'))
        except Exception as e:
            raise CommandError(f'DB backup failed: {e}')

        # 2. Media backup
        media_backup_path = output_dir / f'{backup_id}_media.tar.gz'
        try:
            self._backup_media(media_backup_path)
            self.stdout.write(self.style.SUCCESS(f'  Media backup: {media_backup_path}'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  Media backup failed: {e}'))

        # 3. Optional S3 upload
        if options['upload_s3']:
            try:
                self._upload_to_s3(db_backup_path)
                if media_backup_path.exists():
                    self._upload_to_s3(media_backup_path)
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'  S3 upload failed: {e}'))

        # 4. Cleanup old backups
        self._cleanup_old_backups(output_dir, options['keep_days'])

        # 5. Write backup manifest
        manifest_path = output_dir / f'{backup_id}_manifest.txt'
        with open(manifest_path, 'w') as f:
            f.write(f'ClaimBridge Backup Manifest\n')
            f.write(f'Backup ID: {backup_id}\n')
            f.write(f'Timestamp: {timestamp}\n')
            f.write(f'Database: {db_backup_path.name}\n')
            f.write(f'Media: {media_backup_path.name}\n')
            f.write(f'S3 Uploaded: {options["upload_s3"]}\n')

        self.stdout.write(self.style.SUCCESS(f'Backup complete: {backup_id}'))

    def _backup_database(self, output_path: Path):
        """Run pg_dump and gzip the output."""
        db = settings.DATABASES['default']
        env = os.environ.copy()
        env['PGPASSWORD'] = db.get('PASSWORD', '')
        cmd = [
            'pg_dump',
            '--host', db.get('HOST', 'localhost'),
            '--port', str(db.get('PORT', 5432)),
            '--username', db.get('USER', 'postgres'),
            '--format', 'custom',
            '--compress', '9',
            db.get('NAME', 'claimbridge'),
        ]
        # If using SQLite, use Django's dumpdata instead
        if 'sqlite' in db.get('ENGINE', ''):
            self.stdout.write('  Using SQLite — running dumpdata instead of pg_dump')
            with open(output_path, 'wb') as f:
                with gzip.GzipFile(fileobj=f, mode='wb') as gz:
                    ret = subprocess.run(
                        [sys.executable, 'manage.py', 'dumpdata',
                         '--natural-primary', '--natural-foreign',
                         '--exclude', 'contenttypes', '--exclude', 'auth.permission',
                         '--exclude', 'sessions.session', '--exclude', 'django_celery_beat'],
                        stdout=gz, stderr=subprocess.PIPE,
                    )
                    if ret.returncode != 0:
                        raise CommandError(f'dumpdata failed: {ret.stderr.decode()}')
            return
        with open(output_path, 'wb') as f:
            ret = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, env=env)
            if ret.returncode != 0:
                raise CommandError(f'pg_dump failed: {ret.stderr.decode()}')

    def _backup_media(self, output_path: Path):
        """tar.gz the media directory."""
        media_root = Path(settings.MEDIA_ROOT)
        if not media_root.exists():
            self.stdout.write('  No media directory — skipping media backup')
            return
        ret = subprocess.run([
            'tar', '-czf', str(output_path),
            '-C', str(media_root.parent),
            media_root.name,
        ], stderr=subprocess.PIPE)
        if ret.returncode != 0:
            raise CommandError(f'tar failed: {ret.stderr.decode()}')

    def _upload_to_s3(self, file_path: Path):
        """Upload to S3 using AWS CLI."""
        if not shutil.which('aws'):
            raise RuntimeError('aws CLI not installed — cannot upload to S3')
        bucket = settings.AWS_STORAGE_BUCKET_NAME if hasattr(settings, 'AWS_STORAGE_BUCKET_NAME') else None
        if not bucket:
            raise RuntimeError('AWS_STORAGE_BUCKET_NAME not configured')
        s3_key = f'backups/{file_path.name}'
        ret = subprocess.run([
            'aws', 's3', 'cp', str(file_path),
            f's3://{bucket}/{s3_key}',
            '--storage-class', 'GLACIER',
        ], stderr=subprocess.PIPE)
        if ret.returncode != 0:
            raise CommandError(f'aws s3 cp failed: {ret.stderr.decode()}')

    def _cleanup_old_backups(self, output_dir: Path, keep_days: int):
        """Remove local backups older than keep_days."""
        cutoff = datetime.now(timezone.utc).timestamp() - (keep_days * 86400)
        removed = 0
        for f in output_dir.glob('claimbridge_*'):
            if f.stat().st_mtime < cutoff:
                f.unlink()
                removed += 1
        if removed:
            self.stdout.write(f'  Cleaned up {removed} old backups (>{keep_days} days)')
