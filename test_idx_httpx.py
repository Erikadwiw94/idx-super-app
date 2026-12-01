import httpx
from datetime import datetime, timedelta

print("🔍 Menguji akses API IDX menggunakan library httpx...")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
    "Referer": "https://www.idx.co.id/en/market-data/trading-summary/stock-summary/",
    "Origin": "https://www.idx.co.id",
}

# Coba beberapa tanggal terakhir
for i in range(5):
    target_date = (datetime.now() - timedelta(days=i)).strftime("%Y%m%d")
    url = f"https://www.idx.co.id/primary/TradingSummary/GetStockSummary?start=0&length=9999&date={target_date}"
    
    try:
        # Gunakan httpx.Client, bukan curl_cffi
        with httpx.Client(follow_redirects=True, timeout=15) as client:
            response = client.get(url, headers=HEADERS)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("data"):
                    print(f"✅ BERHASIL! Data ditemukan untuk tanggal: {target_date}")
                    # Cari BBCA
                    for row in data["data"]:
                        if row.get("StockCode", "").upper() == "BBCA":
                            print(f"\n📊 DATA BBCA ({target_date}):")
                            print(f"   Foreign Buy:  {row.get('ForeignBuy', 0):,.0f} lembar")
                            print(f"   Foreign Sell: {row.get('ForeignSell', 0):,.0f} lembar")
                            print(f"   Bid/Offer:    {row.get('Bid', 0):,.0f} / {row.get('Offer', 0):,.0f}")
                            print(f"   Remarks:      '{row.get('Remarks', '')}'")
                            break
                    break
            else:
                print(f"   ❌ Tanggal {target_date}: Status {response.status_code}")
    except Exception as e:
        print(f"   ⚠️  Tanggal {target_date}: {str(e)[:100]}")

