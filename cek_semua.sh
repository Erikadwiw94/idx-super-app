#!/bin/bash
echo "=========================================="
echo "🔍 CEK KESEHATAN SISTEM IDX SUPER TERMINAL"
echo "=========================================="
echo ""
echo "1️⃣  CEK SEMUA PORT/SERVICE:"
echo "---"
for port in 8502 8507 8503 21526 5173 8000 3001 3000 52060 3131; do
    if netstat -tulpn 2>/dev/null | grep -q ":$port "; then
        echo "   🟢 Port $port: ONLINE"
    else
        echo "   🔴 Port $port: OFFLINE"
    fi
done
echo ""
echo "2️⃣  CEK JUMLAH HALAMAN:"
echo "---"
total=$(ls /home/server/idx-super-app/pages/*.py 2>/dev/null | wc -l)
echo "   📄 Total halaman: $total"
echo ""
echo "3️⃣  CEK SINTAKS SEMUA HALAMAN:"
echo "---"
error_count=0
for f in /home/server/idx-super-app/pages/*.py; do
    if ! python3 -m py_compile "$f" 2>/dev/null; then
        echo "   ❌ ERROR: $(basename $f)"
        error_count=$((error_count+1))
    fi
done
if [ $error_count -eq 0 ]; then
    echo "   🟢 Semua halaman OK!"
else
    echo "   ⚠️  $error_count halaman bermasalah."
fi
echo ""
echo "4️⃣  CEK DISK & RAM:"
echo "---"
df -h / | tail -n 1 | awk '{print "   💾 Disk: "$3" digunakan dari "$2" ("$5")"}'
free -h | grep Mem | awk '{print "   🧠 RAM: "$3" digunakan dari "$2}'
echo ""
echo "=========================================="
echo "✅ CEK SELESAI"
echo "=========================================="
