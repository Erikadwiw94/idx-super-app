#!/bin/bash
# Auto-backup stock_data.db — safe dengan WAL mode via sqlite3 .backup
# Retensi: 7 hari terakhir

BACKUP_DIR="$HOME/idx-backups/db"
mkdir -p "$BACKUP_DIR"

DB="/home/server/idx-super-app/stock_data.db"
TS=$(date +%F_%H%M%S)
DEST="$BACKUP_DIR/stock_data_${TS}.db"

# Use sqlite3 .backup — safe dengan concurrent reads/writes + WAL
if [ ! -f "$DB" ]; then
    echo "❌ DB tidak ditemukan: $DB"
    exit 1
fi

# Backup (sqlite command — handles WAL safely)
sqlite3 "$DB" ".backup '$DEST'" 2>&1 | grep -v "wal_checkpoint" || true

# Verify backup
if [ ! -f "$DEST" ] || [ ! -s "$DEST" ]; then
    echo "❌ Backup gagal atau kosong: $DEST"
    exit 1
fi

# Compress
gzip "$DEST"

# Verify gzip
if [ ! -f "${DEST}.gz" ]; then
    echo "❌ Gzip gagal: ${DEST}.gz"
    exit 1
fi

# Rotate: hapus backup lebih dari 7 hari
DELETED=$(find "$BACKUP_DIR" -name "stock_data_*.db.gz" -mtime +7 -print -delete | wc -l)

# Summary
SIZE=$(du -h "${DEST}.gz" | cut -f1)
NUM_BACKUPS=$(ls "$BACKUP_DIR"/stock_data_*.db.gz 2>/dev/null | wc -l)
TOTAL_SIZE=$(du -sh "$BACKUP_DIR" 2>/dev/null | cut -f1)

echo "✅ Backup OK: ${DEST}.gz (${SIZE})"
echo "   Retensi: ${NUM_BACKUPS} backups · total ${TOTAL_SIZE}"
[ "$DELETED" -gt 0 ] && echo "   Rotated: ${DELETED} backup(s) > 7 days"
