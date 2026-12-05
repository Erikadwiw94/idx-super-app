import os
import glob
import shutil

# 1. Cari file Analyzer di folder pages/
files = glob.glob('pages/*nalyzer*.py')
if not files:
    print("❌ File Ultimate AI Analyzer tidak ditemukan di folder 'pages/'")
    exit(1)

target_file = files[0]
print(f"📄 Menemukan file: {target_file}")

with open(target_file, 'r', encoding='utf-8') as f:
    content = f.read()

if "PATCH_DATA_SOURCE" in content:
    print("✅ File sudah dipatch sebelumnya.")
    exit(0)

# 2. Backup file asli agar aman
shutil.copy(target_file, target_file + ".bak")
print(f"💾 Backup dibuat: {target_file}.bak")

# 3. Kode penyuntik (Intersepsi yfinance -> Database Excel)
patch_code = """# --- PATCH_DATA_SOURCE ---
import yfinance as yf
from utils.db_upload import load as load_uploaded
import pandas as pd

_orig_download = yf.download
def _patched_download(tickers, *args, **kwargs):
    ticker = tickers[0] if isinstance(tickers, list) else tickers
    ticker = str(ticker).replace('.JK', '').upper()
    try:
        df = load_uploaded(ticker)
        if not df.empty and len(df) > 0:
            df = df.set_index('date').sort_index()
            df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})
            df['Adj Close'] = df['Close']
            return df[['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']]
    except Exception:
        pass
    return _orig_download(tickers, *args, **kwargs)
yf.download = _patched_download

_orig_ticker = yf.Ticker
class _PatchedTicker:
    def __init__(self, ticker):
        self.ticker = str(ticker).replace('.JK', '').upper()
        self._orig = _orig_ticker(ticker)
    def history(self, *args, **kwargs):
        try:
            df = load_uploaded(self.ticker)
            if not df.empty and len(df) > 0:
                df = df.set_index('date').sort_index()
                df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})
                df['Adj Close'] = df['Close']
                df['Dividends'] = 0.0
                df['Stock Splits'] = 0.0
                return df[['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume', 'Dividends', 'Stock Splits']]
        except Exception:
            pass
        return self._orig.history(*args, **kwargs)
    def __getattr__(self, name):
        return getattr(self._orig, name)
yf.Ticker = _PatchedTicker
# --- END PATCH_DATA_SOURCE ---

"""

# 4. Sisipkan kode ke paling atas file Analyzer
with open(target_file, 'w', encoding='utf-8') as f:
    f.write(patch_code + content)

print("✅ PATCH BERHASIL DITERAPKAN! Halaman Analyzer sekarang akan membaca data dari Excel Anda.")
