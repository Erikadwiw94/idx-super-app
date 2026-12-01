import requests
from curl_cffi import requests as curl_requests
from datetime import datetime, timedelta

# Cari tanggal terakhir yang ada datanya (mundur 7 hari)
print("🔍 Mencari tanggal terakhir yang tersedia di IDX...")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Referer": "https://www.idx.co.id/en/market-data/trading-summary/stock-summary/",
}

found = False
for i in range(7):
    target_date = (datetime.now() - timedelta(days=i)).strftime("%Y%m%d")
    url = f"https://www.idx.co.id/primary/TradingSummary/GetStockSummary?start=0&length=9999&date={target_date}"
    
    try:
        # Coba dengan curl_cffi (bypass Cloudflare)
        session = curl_requests.Session(impersonate="chrome")
        response = session.get(url, headers=HEADERS, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            if data.get("data"):
                print(f"✅ Data ditemukan untuk tanggal: {target_date} (Total: {len(data['data'])} saham)")
                
                # Cari BBCA
                for row in data["data"]:
                    if row.get("StockCode", "").upper() == "BBCA":
                        print(f"\n📊 DATA BBCA ({target_date}):")
                        print(f"   Harga Close:      Rp {row.get('Close', 0):,.0f}")
                        print(f"   Foreign Buy:      {row.get('ForeignBuy', 0):,.0f} lembar")
                        print(f"   Foreign Sell:     {row.get('ForeignSell', 0):,.0f} lembar")
                        
                        fb = row.get('ForeignBuy', 0)
                        fs = row.get('ForeignSell', 0)
                        net = fb - fs
                        print(f"   Net Foreign:      {net:+,.0f} lembar")
                        print(f"   Status:           {'🟢 AKUMULASI' if net > 0 else '🔴 DISTRIBUSI'}")
                        print(f"   Bid:              Rp {row.get('Bid', 0):,.0f} (Vol: {row.get('BidVolume', 0):,.0f})")
                        print(f"   Offer:            Rp {row.get('Offer', 0):,.0f} (Vol: {row.get('OfferVolume', 0):,.0f})")
                        print(f"   Remarks:          '{row.get('Remarks', '')}'")
                        found = True
                        break
                break
    except Exception as e:
        print(f"   ⚠️  Tanggal {target_date}: {str(e)[:80]}")

if not found:
    print("\n❌ Gagal menemukan data. Kemungkinan:")
    print("   1. API IDX diblokir dari IP server Anda")
    print("   2. Format URL/endpoint sudah berubah")
    print("   3. Semua request error (cek error di atas)")

# --- TEST BROKER SUMMARY ---
print("\n" + "="*60)
print("🔍 TEST BROKER SUMMARY API IDX...")
broker_url = f"https://www.idx.co.id/primary/TradingSummary/GetBrokerSummary?start=0&length=9999&date={target_date}"
try:
    session = curl_requests.Session(impersonate="chrome")
    broker_resp = session.get(broker_url, headers=HEADERS, timeout=15)
    if broker_resp.status_code == 200:
        broker_data = broker_resp.json()
        if broker_data.get("data"):
            print(f"✅ Data Broker Summary tersedia untuk tanggal {target_date}")
            print(f"   Total: {len(broker_data['data'])} baris")
            print(f"   Contoh 3 baris pertama:")
            for row in broker_data["data"][:3]:
                print(f"   - Broker: {row.get('IDFirm', '?')} | Stock: {row.get('StockCode', '?')} | Value: {row.get('Value', 0):,.0f}")
        else:
            print("   ❌ Data broker kosong")
    else:
        print(f"   ❌ Status: {broker_resp.status_code}")
except Exception as e:
    print(f"   ❌ Error: {str(e)[:100]}")
