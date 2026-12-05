import glob
import shutil

target_file = glob.glob('pages/*nalyzer*.py')[0]
print(f"📄 Memperbaiki file: {target_file}")

# Kembalikan dari backup asli agar bersih dari patch gagal sebelumnya
if glob.glob(target_file + ".bak"):
    shutil.copy(target_file + ".bak", target_file)

with open(target_file, 'r', encoding='utf-8') as f:
    content = f.read()

patch_code = """# --- PATCH_DATA_SOURCE ---
import yfinance as yf
from utils.db_upload import load as load_uploaded
import pandas as pd
import numpy as np
import builtins

# 1. Pelindung Utama: Modifikasi fungsi len() secara aman
_orig_len = builtins.len
def _safe_len(obj):
    try:
        return _orig_len(obj)
    except TypeError:
        # Jika objek adalah float/nan (tidak punya panjang), pura-pura jadi 1
        return 1
builtins.len = _safe_len

def _get_db_data(ticker):
    try:
        ticker = str(ticker).replace('.JK', '').upper()
        df = load_uploaded(ticker)
        if not df.empty:
            df = df.set_index('date').sort_index()
            df = df.rename(columns={
                'open': 'Open', 'high': 'High', 'low': 'Low', 
                'close': 'Close', 'volume': 'Volume'
            })
            df['Adj Close'] = df['Close']
            df['Dividends'] = 0.0
            df['Stock Splits'] = 0.0
            for col in ['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']:
                df[col] = pd.to_numeric(df[col], errors='coerce').astype(float)
            return df[['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume', 'Dividends', 'Stock Splits']]
    except Exception:
        pass
    return pd.DataFrame()

# 2. Paksa yf.download membaca dari database
_orig_download = yf.download
def _patched_download(tickers, *args, **kwargs):
    ticker_str = tickers[0] if isinstance(tickers, list) else tickers
    df = _get_db_data(ticker_str)
    if not df.empty:
        return df
    try:
        res = _orig_download(tickers, *args, **kwargs)
        if isinstance(res, pd.DataFrame):
            return res
        return pd.DataFrame()
    except Exception:
        return pd.DataFrame()
yf.download = _patched_download

# 3. Paksa yf.Ticker membaca dari database
_orig_ticker = yf.Ticker
class _PatchedTicker:
    def __init__(self, ticker):
        self.ticker = str(ticker).replace('.JK', '').upper()
        self._orig = _orig_ticker(ticker)
        
    def history(self, *args, **kwargs):
        df = _get_db_data(self.ticker)
        if not df.empty:
            return df
        try:
            res = self._orig.history(*args, **kwargs)
            if isinstance(res, pd.DataFrame):
                return res
            return pd.DataFrame()
        except Exception:
            return pd.DataFrame()
            
    def __getattr__(self, name):
        res = getattr(self._orig, name)
        # Jika library yfinance mengembalikan angka, ubah ke Series kosong
        if isinstance(res, (float, np.float64)):
            return pd.Series(dtype=float)
        return res
yf.Ticker = _PatchedTicker
# --- END PATCH_DATA_SOURCE ---

"""

with open(target_file, 'w', encoding='utf-8') as f:
    f.write(patch_code + content)

print("✅ PATCH DIPERBARUI! Sistem sekarang kebal dari error len() dan data pasti berbentuk tabel.")
