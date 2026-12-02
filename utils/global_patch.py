import yfinance as yf
import pandas as pd
import numpy as np
import builtins
from utils.db_upload import load as load_uploaded

# 1. Pelindung len() agar tidak crash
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
    dates = [pd.Timestamp.now()]
    dummy = pd.DataFrame(index=dates, columns=['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume', 'Dividends', 'Stock Splits'])
    dummy[:] = np.nan
    return dummy

def _merge_data(df_orig, df_excel):
    """Menggabungkan data original (utama) dan data Excel (tambahan)"""
    if not df_orig.empty and not df_excel.empty:
        # Standarisasi index ke Datetime
        df_orig.index = pd.to_datetime(df_orig.index).tz_localize(None)
        df_excel.index = pd.to_datetime(df_excel.index).tz_localize(None)
        
        # Pastikan kolom sama
        common_cols = ['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']
        df_orig = df_orig[[c for c in common_cols if c in df_orig.columns]]
        df_excel = df_excel[[c for c in common_cols if c in df_excel.columns]]
        
        # Gabungkan: Original di atas, Excel di bawah
        combined = pd.concat([df_orig, df_excel])
        # Jika ada tanggal yang sama, hapus duplikat dan simpan yang terakhir (Data Excel)
        combined = combined[~combined.index.duplicated(keep='last')]
        return combined.sort_index()
    elif not df_orig.empty:
        return df_orig
    elif not df_excel.empty:
        return df_excel
    return _get_dummy_df()

# 2. Patch yf.download (Prioritas Utama: Original, Tambahan: Excel)
_orig_download = yf.download
def _patched_download(tickers, *args, **kwargs):
    ticker_str = tickers[0] if isinstance(tickers, list) else tickers
    
    # Ambil data original dulu
    try:
        res = _orig_download(tickers, *args, **kwargs)
        if isinstance(res, pd.DataFrame) and not res.empty:
            df_orig = res.copy()
            if isinstance(df_orig.columns, pd.MultiIndex):
                df_orig.columns = df_orig.columns.get_level_values(0)
        else:
            df_orig = pd.DataFrame()
    except Exception:
        df_orig = pd.DataFrame()

    # Ambil data Excel
    df_excel = _get_db_data(ticker_str)
    
    # Gabungkan
    return _merge_data(df_orig, df_excel)
yf.download = _patched_download

# 3. Patch yf.Ticker
_orig_ticker = yf.Ticker
class _PatchedTicker:
    def __init__(self, ticker):
        self.ticker = str(ticker).replace('.JK', '').upper()
        self._orig = _orig_ticker(ticker)
        
    def history(self, *args, **kwargs):
        # Ambil data original dulu
        try:
            res = self._orig.history(*args, **kwargs)
            if isinstance(res, pd.DataFrame) and not res.empty:
                df_orig = res.copy()
                if isinstance(df_orig.columns, pd.MultiIndex):
                    df_orig.columns = df_orig.columns.get_level_values(0)
            else:
                df_orig = pd.DataFrame()
        except Exception:
            df_orig = pd.DataFrame()

        # Ambil data Excel
        df_excel = _get_db_data(self.ticker)
        
        # Gabungkan
        return _merge_data(df_orig, df_excel)
            
    def __getattr__(self, name):
        res = getattr(self._orig, name)
        if isinstance(res, dict):
            return {k: pd.Series([v]) if isinstance(v, (float, np.float64)) else v for k, v in res.items()}
        if isinstance(res, (float, np.float64)):
            return pd.Series([res])
        return res
yf.Ticker = _PatchedTicker

print("✅ Global Patch Berhasil Dimuat: Data Original diutamakan, Data Excel ditambahkan.")
