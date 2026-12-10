#!/bin/bash

export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"
export PGPASSWORD="${DB_PASS:-muzica_pass_2026}"
DB_NAME="${DB_NAME:-magazin_muzica_db}"
DB_USER="${DB_USER:-luca_muzica}"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
FISIER="backup_$(date +%Y%m%d_%H%M%S).sql"

if pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" \
    --data-only --inserts --column-inserts --no-owner \
    --table='django.magazin_muzica_*' -f "$FISIER"; then
    echo "Backup creat: $FISIER"
else
    echo "Eroare la crearea backup-ului!"
    exit 1
fi
