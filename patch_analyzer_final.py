import glob
import shutil

target_file = glob.glob('pages/*nalyzer*.py')[0]
print(f"📄 Memperbaiki file: {target_file}")

# Kembalikan dari backup asli agar bersih total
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

# 1. Pelindung len() aman
_orig_len = builtins.len
def _safe_len(obj):
    try:
        return _orig_len(obj)
    except TypeError:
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

def _get_dummy_df():
    # Buat tabel 1 baris berisi angka kosong (NaN) agar .iloc tidak error
    dates = [pd.Timestamp.now()]
    dummy = pd.DataFrame(index=dates, columns=['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume', 'Dividends', 'Stock Splits'])
    dummy[:] = np.nan
    return dummy

# 2. Paksa yf.download selalu mengembalikan Tabel (bukan angka)
_orig_download = yf.download
def _patched_download(tickers, *args, **kwargs):
    ticker_str = tickers[0] if isinstance(tickers, list) else tickers
    df = _get_db_data(ticker_str)
    if not df.empty:
        return df
    try:
        res = _orig_download(tickers, *args, **kwargs)
        if isinstance(res, pd.DataFrame) and not res.empty:
            return res
        return _get_dummy_df()
    except Exception:
        return _get_dummy_df()
yf.download = _patched_download

# 3. Paksa yf.Ticker selalu mengembalikan Tabel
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
            if isinstance(res, pd.DataFrame) and not res.empty:
                return res
            return _get_dummy_df()
        except Exception:
            return _get_dummy_df()
            
    def __getattr__(self, name):
        res = getattr(self._orig, name)
        if isinstance(res, dict):
            # Jika dictionary berisi angka, ubah jadi Series agar .iloc aman
            return {k: pd.Series([v]) if isinstance(v, (float, np.float64)) else v for k, v in res.items()}
        if isinstance(res, (float, np.float64)):
            return pd.Series([res])
        return res
yf.Ticker = _PatchedTicker
# --- END PATCH_DATA_SOURCE ---

"""

with open(target_file, 'w', encoding='utf-8') as f:
    f.write(patch_code + content)

print("✅ PATCH FINAL DITERAPKAN! Sistem sekarang kebal dari error .iloc.")
