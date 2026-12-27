#!/bin/bash
# IDX Super App — comprehensive health check

echo "╔════════════════════════════════════════════════════════╗"
echo "║         IDX SUPER APP — HEALTH CHECK                   ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

cd /home/server/idx-super-app
source venv/bin/activate

# 1. Streamlit
echo "=== 1. Streamlit ==="
code=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8501 2>/dev/null)
echo "HTTP: $code"
if [ "$code" = "200" ]; then echo "  ✅ Running"; else echo "  ❌ Down"; fi
echo ""

# 2. Database
echo "=== 2. Database ==="
rows=$(sqlite3 stock_data.db "SELECT COUNT(*) FROM uploaded_prices;" 2>/dev/null)
latest=$(sqlite3 stock_data.db "SELECT MAX(date) FROM uploaded_prices;" 2>/dev/null)
bad=$(sqlite3 stock_data.db "SELECT COUNT(*) FROM uploaded_prices WHERE source_file LIKE '%202608%' AND date LIKE '2026-01-%';" 2>/dev/null)
echo "  Rows: $rows"
echo "  Latest date: $latest"
if [ "$bad" = "0" ]; then
    echo "  ✅ Tanggal OK (0 bad dates)"
else
    echo "  ⚠️  $bad bad dates (08→01 bug)"
fi
echo ""

# 3. Modules
echo "=== 3. Analyzer modules ==="
n_modules=$(ls utils/analyzer/*.py 2>/dev/null | wc -l)
echo "  Total modules: $n_modules"
ls utils/analyzer/*.py 2>/dev/null | xargs -n1 basename | head -20
echo ""

# 4. Libraries
echo "=== 4. Key libraries ==="
for lib in pandas numpy pandas_ta_classic pine_ta numta tulip_rs quantjourney_ti talipp market_profile ta tabox portfolio_lib finkit kand; do
    python3 -c "import $lib" 2>/dev/null && echo "  ✅ $lib" || echo "  ❌ $lib"
done
echo ""

# 5. fzn0x/idx
echo "=== 5. fzn0x/idx ==="
idx --version 2>&1 | head -1
idx stockbit status 2>&1 | grep -E "logged in|access token|refresh token" | head -3
echo ""

# 6. Cron
echo "=== 6. Cron ==="
crontab -l 2>/dev/null | grep -E "daily_update|idx-super" || echo "  (no relevant cron)"
echo ""

# 7. Recent errors in log
echo "=== 7. Recent errors ==="
errs=$(tail -100 streamlit.log 2>/dev/null | grep -iE "traceback|error:|exception" | wc -l)
echo "  Errors in last 100 lines: $errs"
if [ "$errs" -gt 0 ]; then
    tail -100 streamlit.log 2>/dev/null | grep -iE "traceback|error:|exception" | tail -5
fi
echo ""

# 8. Page 100 sections count
echo "=== 8. Page 100 sections ==="
sections=$(grep -c "^# ==================== " "pages/100_🎯_All_In_One_Analyzer.py" 2>/dev/null)
echo "  Total sections: $sections"
grep "^# ==================== " "pages/100_🎯_All_In_One_Analyzer.py" 2>/dev/null | head -25
echo ""

echo "╔════════════════════════════════════════════════════════╗"
echo "║                    SELESAI                            ║"
echo "╚════════════════════════════════════════════════════════╝"
