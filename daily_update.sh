#!/bin/bash
cd /home/server/idx-super-app || exit 1
source venv/bin/activate
LOG=/home/server/idx-super-app/daily_update.log
echo "=== Mulai Update: $(date) ===" >> "$LOG"

python3 - <<'PYEOF' >> "$LOG" 2>&1
import sys
sys.path.insert(0, "/home/server/idx-super-app")
from utils.data_hybrid import refresh_db_from_excel
r = refresh_db_from_excel("/home/server/idx-super-app/data/excel_eod")
print(f"Import Excel: imported={r['imported']} skipped={r['skipped']} errors={len(r['errors'])}")
for e in r['errors'][:10]:
    print(f"  ERROR: {e}")
PYEOF

if [ -f update_all_stocks.py ]; then
    python update_all_stocks.py >> "$LOG" 2>&1
fi

echo "=== Selesai Update: $(date) ===" >> "$LOG"
