#!/bin/bash
# IDX Super App — health check semua integrasi

echo "╔══════════════════════════════════════════════════════════╗"
echo "║         IDX SUPER APP — HEALTH CHECK                     ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

cd /home/server/idx-super-app
source venv/bin/activate

# 1. Streamlit
echo "=== 1. Streamlit ==="
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://localhost:8501
ps aux | grep -c "[s]treamlit run" | xargs echo "Process count:"
echo ""

# 2. DB
echo "=== 2. Database ==="
sqlite3 stock_data.db "SELECT COUNT(*) as rows FROM uploaded_prices;"
sqlite3 stock_data.db "SELECT MAX(date) as latest, MIN(date) as earliest FROM uploaded_prices;"
sqlite3 stock_data.db "SELECT COUNT(*) as bad_dates FROM uploaded_prices WHERE source_file LIKE '%202608%' AND date LIKE '2026-01-%';"
echo ""

# 3. Modules
echo "=== 3. Modules ==="
ls utils/analyzer/*.py 2>/dev/null | xargs -n1 basename
echo ""

# 4. Libraries
echo "=== 4. Libraries ==="
for lib in pandas numpy pandas_ta_classic pine_ta numta tulip_rs quantjourney_ti talipp; do
    python3 -c "import $lib; print('  ✅ $lib')" 2>/dev/null || echo "  ❌ $lib"
done
echo ""

# 5. fzn0x
echo "=== 5. fzn0x/idx ==="
idx --version 2>&1 | head -1
idx stockbit status 2>&1 | grep -E "logged|expires" | head -2
echo ""

# 6. Cron
echo "=== 6. Cron ==="
crontab -l 2>/dev/null | grep -E "idx-super|daily_update" || echo "  (no daily_update cron)"
echo ""

# 7. Logs
echo "=== 7. Recent errors in streamlit.log ==="
tail -50 streamlit.log 2>/dev/null | grep -iE "error|exception|traceback" | head -5 || echo "  ✅ No recent errors"
