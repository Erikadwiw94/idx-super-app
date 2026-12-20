#!/bin/bash
# Daily update untuk IDX Super App
# Update: import Excel baru → update harga → refresh DB

cd /home/server/idx-super-app || exit 1
source venv/bin/activate

LOG=/home/server/idx-super-app/daily_update.log
echo "=== Mulai Update: $(date) ===" >> "$LOG"

# 1. Auto-import Excel baru (kalau ada di data/excel_eod/)
python3 - <<'PYEOF' >> "$LOG" 2>&1
import sys
sys.path.insert(0, "/home/server/idx-super-app")
from utils.data_hybrid import refresh_db_from_excel
r = refresh_db_from_excel("/home/server/idx-super-app/data/excel_eod")
print(f"Import Excel: imported={r['imported']} skipped={r['skipped']} errors={len(r['errors'])}")
for e in r['errors'][:10]:
    print(f"  ERROR: {e}")
PYEOF

# 2. Update harga via yfinance (kalau script-nya ada)
if [ -f update_all_stocks.py ]; then
    python update_all_stocks.py >> "$LOG" 2>&1
fi

# 3. Update harga via fzn idx (kalau perlu — comment dulu, aktifkan nanti)
# idx stocks screen -f 'mcap>5T' > /dev/null 2>> "$LOG" || true

echo "=== Selesai Update: $(date) ===" >> "$LOG"
