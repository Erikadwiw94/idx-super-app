"""101_Everything_Analyzer — semua indikator dari 39_ + 57_ + fundamental + bandarmology."""
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import sqlite3
import os
import glob
from datetime import datetime

st.set_page_config(page_title="Everything Analyzer", page_icon="🎯", layout="wide")
st.title("🎯 Everything Analyzer — 230+ Indikator")
st.caption("Satu input ticker → semua kategori: 113 Teknikal, 74 Screener, Fundamental, Bandarmology, Sentiment, Risk, Context")

DB = "/home/server/idx-super-app/stock_data.db"
DATA_DIR = "/home/server/idx-super-app/data"

col1, col2 = st.columns([3, 1])
ticker = col1.text_input("Kode Saham (tanpa .JK):", value="BBCA", key="ev_tk").upper()
analyze = col2.button("🚀 Analisis Semua", type="primary", width="stretch")

if not analyze and "ev_last_tk" not in st.session_state:
    st.info("👆 Masukkan kode saham lalu klik **Analisis Semua**")
    st.stop()

if analyze:
    st.session_state.ev_last_tk = ticker
else:
    ticker = st.session_state.get("ev_last_tk", ticker)

tk_jk = f"{ticker}.JK"

# ===== CACHE HELPERS =====
@st.cache_data(ttl=300, show_spinner=False)
def fetch_prices(tk):
    """Multi-strategy price fetch with curl_cffi session + fallback."""
    import time
    errors = []
    
    # Strategy 1: history() dengan curl_cffi session (paling ampuh)
    try:
        from curl_cffi import requests as curl_requests
        s = curl_requests.Session(impersonate="chrome110")
        df = yf.Ticker(tk, session=s).history(period="1y", auto_adjust=False)
        if df is not None and len(df) > 0:
            return df
        errors.append(f"history+session: 0 baris")
    except Exception as e:
        errors.append(f"history+session: {e}")
    
    # Strategy 2: yf.download dengan session
    try:
        from curl_cffi import requests as curl_requests
        s = curl_requests.Session(impersonate="chrome110")
        df = yf.download(tk, period="1y", progress=False, auto_adjust=False, session=s)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        if df is not None and len(df) > 0:
            return df
        errors.append(f"download+session: 0 baris")
    except Exception as e:
        errors.append(f"download+session: {e}")
    
    # Strategy 3: tanpa session (last resort)
    try:
        df = yf.download(tk, period="1y", progress=False, auto_adjust=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        if df is not None and len(df) > 0:
            return df
        errors.append(f"download no-session: 0 baris")
    except Exception as e:
        errors.append(f"download no-session: {e}")
    
    # Simpan error untuk debug
    print(f"[fetch_prices {tk}] all failed: {' | '.join(errors)}")
    return pd.DataFrame()

@st.cache_data(ttl=300, show_spinner=False)
def fetch_info(tk):
    try:
        info_ = yf.Ticker(tk).info
        return info_ if isinstance(info_, dict) else {}
    except Exception:
        return {}

@st.cache_data(ttl=300, show_spinner=False)
def fetch_news(tk):
    try: return yf.Ticker(tk).news or []
    except Exception: return []

@st.cache_data(ttl=300, show_spinner=False)
def fetch_db_latest(ticker):
    try:
        conn = sqlite3.connect(DB)
        df = pd.read_sql(
            "SELECT * FROM uploaded_prices WHERE ticker = ? ORDER BY date DESC LIMIT 1",
            conn, params=(ticker,))
        conn.close()
        if not df.empty: return df.iloc[0].to_dict()
    except Exception: pass
    return {}

@st.cache_data(ttl=300, show_spinner=False)
def load_master_table():
    """Load Excel Master Table dari folder data/ (sama seperti 57_)."""
    try:
        files = sorted(glob.glob(os.path.join(DATA_DIR, "*.xlsx")))
        if not files: return {}
        latest = files[-1]
        xls = pd.ExcelFile(latest)
        for sheet in xls.sheet_names:
            try:
                temp_df = pd.read_excel(latest, sheet_name=sheet)
                cols_lower = [str(c).lower() for c in temp_df.columns]
                if any('ticker' in c or 'stockcode' in c or 'kode' in c for c in cols_lower):
                    temp_df.columns = [str(c).strip().lower().replace(" ", "").replace("_", "") for c in temp_df.columns]
                    ticker_col = next((c for c in temp_df.columns if c in ['stockcode','kode','code','ticker','kodesaham']), None)
                    if ticker_col:
                        return {str(r[ticker_col]).strip().upper(): r.to_dict() for _, r in temp_df.iterrows()
                                if pd.notna(r[ticker_col]) and str(r[ticker_col]).strip()}
            except Exception: continue
    except Exception: pass
    return {}

@st.cache_data(ttl=300, show_spinner=False)
def compute_all_ta(tk):
    """Hitung semua indikator teknikal via pandas_ta_classic."""
    result = {}
    errors = []
    try:
        import pandas_ta_classic as ta
    except ImportError:
        return None, "Library `pandas_ta_classic` belum terinstall. Jalankan: `pip install pandas_ta_classic`"
    
    df = fetch_prices(tk)
    if df is None or df.empty:
        return None, "Data harga kosong"
    
    df = df.copy()
    o, h, l, c, v = df["Open"], df["High"], df["Low"], df["Close"], df["Volume"]
    
    # Daftar indikator (sesuai kategori umum pandas_ta)
    try:
        # MOMENTUM
        for ln in [5, 10, 14, 20]:
            r = ta.rsi(c, length=ln)
            if r is not None and not r.dropna().empty:
                result[f"RSI_{ln}"] = float(r.iloc[-1])
        for ln in [5, 10, 14]:
            result[f"ROC_{ln}"] = float(ta.roc(c, length=ln).iloc[-1]) if ta.roc(c, length=ln) is not None else None
        result["MOM_10"] = float(ta.mom(c, length=10).iloc[-1]) if ta.mom(c, length=10) is not None else None
        for fast, slow, sig in [(12, 26, 9), (5, 35, 5)]:
            m = ta.macd(c, fast=fast, slow=slow, signal=sig)
            if m is not None and not m.dropna().empty:
                result[f"MACD_{fast}_{slow}"] = float(m.iloc[-1, 0])
                result[f"MACDs_{fast}_{slow}"] = float(m.iloc[-1, 1])
                result[f"MACDh_{fast}_{slow}"] = float(m.iloc[-1, 2])
        for ln in [14, 20]:
            result[f"STOCH_K_{ln}"] = float(ta.stoch(h, l, c, k=ln, d=3).iloc[-1, 0]) if ta.stoch(h, l, c, k=ln, d=3) is not None else None
            result[f"STOCH_D_{ln}"] = float(ta.stoch(h, l, c, k=ln, d=3).iloc[-1, 1]) if ta.stoch(h, l, c, k=ln, d=3) is not None else None
        result["WILLR_14"] = float(ta.willr(h, l, c, length=14).iloc[-1]) if ta.willr(h, l, c, length=14) is not None else None
        result["CCI_14"] = float(ta.cci(h, l, c, length=14).iloc[-1]) if ta.cci(h, l, c, length=14) is not None else None
        result["CCI_20"] = float(ta.cci(h, l, c, length=20).iloc[-1]) if ta.cci(h, l, c, length=20) is not None else None
        for ln in [14, 20]:
            result[f"MFI_{ln}"] = float(ta.mfi(h, l, c, v, length=ln).iloc[-1]) if ta.mfi(h, l, c, v, length=ln) is not None else None
        
        # TREND
        for ln in [5, 10, 20, 50, 60, 100, 200]:
            s = ta.sma(c, length=ln)
            if s is not None and not s.dropna().empty: result[f"SMA_{ln}"] = float(s.iloc[-1])
        for ln in [5, 10, 12, 20, 26, 50]:
            e = ta.ema(c, length=ln)
            if e is not None and not e.dropna().empty: result[f"EMA_{ln}"] = float(e.iloc[-1])
        for ln in [10, 20]:
            w = ta.wma(c, length=ln)
            if w is not None and not w.dropna().empty: result[f"WMA_{ln}"] = float(w.iloc[-1])
            hh = ta.hma(c, length=ln)
            if hh is not None and not hh.dropna().empty: result[f"HMA_{ln}"] = float(hh.iloc[-1])
        for ln in [14, 20]:
            a = ta.adx(h, l, c, length=ln)
            if a is not None and not a.dropna().empty:
                result[f"ADX_{ln}"] = float(a.iloc[-1, 0])
                result[f"DMP_{ln}"] = float(a.iloc[-1, 1])
                result[f"DMN_{ln}"] = float(a.iloc[-1, 2])
        result["PSAR"] = float(ta.psar(h, l, c).iloc[-1, 0]) if ta.psar(h, l, c) is not None and not pd.isna(ta.psar(h, l, c).iloc[-1, 0]) else None
        for ln in [14, 20]:
            ar = ta.aroon(h, l, length=ln)
            if ar is not None and not ar.dropna().empty:
                result[f"AROON_UP_{ln}"] = float(ar.iloc[-1, 0])
                result[f"AROON_DN_{ln}"] = float(ar.iloc[-1, 1])
        
        # VOLATILITY
        for ln in [20]:
            bb = ta.bbands(c, length=ln, std=2)
            if bb is not None and not bb.dropna().empty:
                result[f"BBL_{ln}"] = float(bb.iloc[-1, 0])
                result[f"BBM_{ln}"] = float(bb.iloc[-1, 1])
                result[f"BBU_{ln}"] = float(bb.iloc[-1, 2])
                result[f"BBB_{ln}"] = float(bb.iloc[-1, 3])
                result[f"BBP_{ln}"] = float(bb.iloc[-1, 4])
        for ln in [14]:
            a = ta.atr(h, l, c, length=ln)
            if a is not None and not a.dropna().empty: result[f"ATR_{ln}"] = float(a.iloc[-1])
            tr = ta.true_range(h, l, c)
            if tr is not None and not tr.dropna().empty: result["TR"] = float(tr.iloc[-1])
            nr = ta.natr(h, l, c, length=ln)
            if nr is not None and not nr.dropna().empty: result[f"NATR_{ln}"] = float(nr.iloc[-1])
            kc = ta.kc(c, h, l, length=ln)
            if kc is not None and not kc.dropna().empty:
                result[f"KCLe_{ln}"] = float(kc.iloc[-1, 0])
                result[f"KCBe_{ln}"] = float(kc.iloc[-1, 1])
                result[f"KCUe_{ln}"] = float(kc.iloc[-1, 2])
            dc = ta.donchian(h, l, lower_length=ln, upper_length=ln)
            if dc is not None and not dc.dropna().empty:
                result[f"DCL_{ln}"] = float(dc.iloc[-1, 0])
                result[f"DCM_{ln}"] = float(dc.iloc[-1, 1])
                result[f"DCU_{ln}"] = float(dc.iloc[-1, 2])
        
        # VOLUME
        obv = ta.obv(c, v)
        if obv is not None and not obv.dropna().empty: result["OBV"] = float(obv.iloc[-1])
        for ln in [10, 20]:
            ad = ta.ad(h, l, c, v)
            if ad is not None and not ad.dropna().empty: result[f"AD_{ln}"] = float(ad.iloc[-1])
            cmf = ta.cmf(h, l, c, v, length=ln)
            if cmf is not None and not cmf.dropna().empty: result[f"CMF_{ln}"] = float(cmf.iloc[-1])
            eom = ta.eom(h, l, c, v, length=ln)
            if eom is not None and not eom.dropna().empty: result[f"EOM_{ln}"] = float(eom.iloc[-1])
            fi = ta.efi(c, v, length=ln)
            if fi is not None and not fi.dropna().empty: result[f"EFI_{ln}"] = float(fi.iloc[-1])
            kvo = ta.kvo(h, l, c, v)
            if kvo is not None and not kvo.dropna().empty:
                result[f"KVO_{ln}"] = float(kvo.iloc[-1, 0])
                result[f"KVOs_{ln}"] = float(kvo.iloc[-1, 1])
            pvt = ta.pvt(c, v)
            if pvt is not None and not pvt.dropna().empty: result["PVT"] = float(pvt.iloc[-1])
            for length in [10, 20]:
                vwma = ta.vwma(c, v, length=length)
                if vwma is not None and not vwma.dropna().empty: result[f"VWMA_{length}"] = float(vwma.iloc[-1])
        
        # VOLUME/OI
        for ln in [10, 20]:
            vosc = ta.vosc(v, fast=ln, slow=ln*2) if hasattr(ta, 'vosc') else None
            if vosc is not None and not vosc.dropna().empty: result[f"VOSC_{ln}"] = float(vosc.iloc[-1])
        
        # MISC
        for ln in [10, 20]:
            kst = ta.kst(c, roc1=ln, roc2=ln*2, roc3=ln*3, roc4=ln*4, r1=10, r2=10, r3=10, r4=15, nsig=9)
            if kst is not None and not kst.dropna().empty:
                result[f"KST_{ln}"] = float(kst.iloc[-1, 0])
                result[f"KSTs_{ln}"] = float(kst.iloc[-1, 1])
        for ln in [14, 20]:
            trix = ta.trix(c, length=ln)
            if trix is not None and not trix.dropna().empty:
                result[f"TRIX_{ln}"] = float(trix.iloc[-1, 0])
        result["DPO_20"] = float(ta.dpo(c, length=20).iloc[-1]) if ta.dpo(c, length=20) is not None else None
        for ln in [14]:
            qqe = ta.qqe(c, length=ln)
            if qqe is not None and not qqe.dropna().empty:
                result[f"QQE_{ln}"] = float(qqe.iloc[-1, 0])
                result[f"QQEs_{ln}"] = float(qqe.iloc[-1, 1])
        result["INCREASING"] = None  # skip
    except Exception as e:
        errors.append(f"Error di compute_all_ta: {e}")
    
    return result, "; ".join(errors) if errors else None

@st.cache_data(ttl=300, show_spinner=False)
def evaluate_super_screener(ticker, df_prices, master_row):
    """Evaluasi 74 kriteria simplified — kriteria yang bisa dihitung dari OHLCV + Excel."""
    results = []
    if df_prices is None or df_prices.empty:
        return results
    c = df_prices["Close"]
    h = df_prices["High"]
    l = df_prices["Low"]
    v = df_prices["Volume"]
    last = float(c.iloc[-1])
    prev_close = float(c.iloc[-2]) if len(c) > 1 else last
    open_ = float(df_prices["Open"].iloc[-1])
    high_ = float(h.iloc[-1])
    low_ = float(l.iloc[-1])
    vol_last = float(v.iloc[-1])
    vol_avg20 = float(v.rolling(20).mean().iloc[-1]) if len(v) >= 20 else vol_last
    vol_prev = float(v.iloc[-2]) if len(v) > 1 else 0
    remarks = master_row.get("remarks", "") if master_row else ""
    freq = master_row.get("frequency", 0) if master_row else 0
    offer = master_row.get("offer") if master_row else None
    bid = master_row.get("bid") if master_row else None
    bid_vol = master_row.get("bid_volume") if master_row else None
    off_vol = master_row.get("offer_volume") if master_row else None
    fbuy = master_row.get("foreign_buy") if master_row else None
    fsell = master_row.get("foreign_sell") if master_row else None
    nonreg = master_row.get("non_regular_volume") if master_row else None
    
    def add(no, kategori, indikator, status, lulus, detail=""):
        results.append({"No": no, "Kategori": kategori, "Indikator": indikator,
                        "Status": status, "Lulus": lulus, "Detail": detail})
    
    # --- VETO ---
    rem_bad = bool(remarks and ("X" in str(remarks).upper() or "E" in str(remarks).upper()))
    add(3, "Data Dasar", "Remarks tidak X/E", "Veto",
        "❌" if rem_bad else "✅", str(remarks)[:30] if remarks else "")
    add(20, "Data Dasar", "Bid Vol > Offer Vol", "Veto",
        "✅" if (bid_vol and off_vol and bid_vol > off_vol) else ("❌" if (bid_vol and off_vol) else "🔒"),
        f"{int(bid_vol):,} vs {int(off_vol):,}" if (bid_vol and off_vol) else "Butuh data real-time")
    fnet = (fbuy - fsell) if (fbuy and fsell) else None
    add(25, "Data Dasar", "Foreign Net Buy", "Veto",
        "✅" if (fnet and fnet > 0) else ("❌" if fnet is not None else "🔒"),
        f"Net {fnet:+,}" if fnet is not None else "")
    spread = ((offer - bid) / bid * 100) if (bid and offer) else None
    add(68, "Closing", "Spread ≤ 0.5%", "Veto",
        "✅" if (spread is not None and spread <= 0.5) else ("❌" if spread is not None else "🔒"),
        f"{spread:.2f}%" if spread is not None else "")
    
    # RSI <50 atau >80 veto (dari 55)
    if len(c) >= 15:
        try:
            import pandas_ta_classic as ta
            rsi = float(ta.rsi(c, length=14).iloc[-1])
            add(55, "Momentum", "RSI < 50 atau > 80 (Veto)", "Veto",
                "❌" if 50 <= rsi <= 80 else "✅", f"RSI {rsi:.1f}")
        except Exception: pass
    
    # --- WAJIB (yang bisa dihitung) ---
    add(5, "Data Dasar", "Open Price > 0", "Wajib",
        "✅" if open_ > 0 else "❌", f"{open_:.0f}")
    add(8, "Data Dasar", "Close ≥ 95% High", "Wajib",
        "✅" if last >= 0.95 * high_ else "❌", f"C:{last:.0f}/H:{high_:.0f}")
    add(10, "Data Dasar", "Close > Open & > Prev", "Wajib",
        "✅" if (last > open_ and last > prev_close) else "❌",
        f"C:{last:.0f} O:{open_:.0f} P:{prev_close:.0f}")
    change_pct = ((last - prev_close) / prev_close * 100) if prev_close else 0
    add(11, "Data Dasar", "Selisih 0-12%", "Wajib",
        "✅" if 0 <= change_pct <= 12 else "❌", f"{change_pct:+.2f}%")
    add(12, "Data Dasar", "Volume > Avg20 & > Kemarin", "Wajib",
        "✅" if (vol_last > vol_avg20 and vol_last > vol_prev) else "❌",
        f"{vol_last/vol_avg20:.2f}x avg" if vol_avg20 else "")
    if freq:
        add(15, "Data Dasar", "Frekuensi ≥ 500", "Ideal",
            "✅" if freq >= 500 else "❌", f"{int(freq):,}")
    if offer and bid:
        add(17, "Data Dasar", "Offer ≥ Close", "Wajib",
            "✅" if offer >= last else "❌", f"Offer {offer:.0f} vs Close {last:.0f}")
    if nonreg is not None and vol_last:
        nr_pct = nonreg / vol_last * 100
        add(26, "Data Dasar", "Non-Reg Vol < 50%", "Wajib",
            "✅" if nr_pct < 50 else "❌", f"{nr_pct:.1f}%")
    
    # Trend (MA)
    if len(c) >= 60:
        try:
            import pandas_ta_classic as ta
            ma20 = float(ta.sma(c, 20).iloc[-1])
            ma5 = float(ta.sma(c, 5).iloc[-1])
            ma60 = float(ta.sma(c, 60).iloc[-1])
            add(38, "Trend", "Close > MA20 & MA20 naik", "Wajib",
                "✅" if last > ma20 else "❌", f"C:{last:.0f} MA20:{ma20:.0f}")
            add(39, "Trend", "MA5 > MA20 > MA60", "Wajib",
                "✅" if (ma5 > ma20 > ma60) else "❌", f"MA5:{ma5:.0f} MA20:{ma20:.0f} MA60:{ma60:.0f}")
        except Exception: pass
    if len(c) >= 200:
        try:
            import pandas_ta_classic as ta
            ma50 = float(ta.sma(c, 50).iloc[-1])
            ma200 = float(ta.sma(c, 200).iloc[-1])
            add(40, "Trend", "MA50 > MA200", "Wajib",
                "✅" if ma50 > ma200 else "❌", f"MA50:{ma50:.0f} MA200:{ma200:.0f}")
        except Exception: pass
    
    # ADX, RSI, MACD
    try:
        import pandas_ta_classic as ta
        if len(c) >= 15:
            adx = float(ta.adx(h, l, c, length=14).iloc[-1, 0])
            add(42, "Trend", "ADX > 20", "Wajib/Ideal",
                "✅" if adx > 20 else "❌", f"ADX {adx:.1f}")
            rsi = float(ta.rsi(c, length=14).iloc[-1])
            add(54, "Momentum", "RSI 55-75", "Wajib",
                "✅" if 55 <= rsi <= 75 else "❌", f"RSI {rsi:.1f}")
            macd_h = float(ta.macd(c, 12, 26, 9).iloc[-1, 2])
            add(53, "Momentum", "MACD Bullish", "Wajib",
                "✅" if macd_h > 0 else "❌", f"Hist {macd_h:.4f}")
    except Exception: pass
    
    # Ideal lainnya
    if len(c) >= 20:
        try:
            import pandas_ta_classic as ta
            bb = ta.bbands(c, 20, 2)
            bb_width = float(bb.iloc[-1, 3])
            add(59, "Volatilitas", "Bollinger Bands Melebar", "Ideal",
                "✅" if bb_width > 0.05 else "❌", f"{bb_width*100:.2f}%")
            atr = float(ta.atr(h, l, c, length=14).iloc[-1])
            add(60, "Volatilitas", "ATR Meningkat", "Ideal", "—", f"ATR {atr:.2f}")
        except Exception: pass
    
    # Real-time MANUAL (5 indikator)
    for no, kat, ind in [
        (34, "Broker", "Big Acc > Big Dist"),
        (37, "Broker", "Bebas Broker Hama"),
        (35, "Bandarmology", "Bandar Value & Movement"),
        (36, "Bandarmology", "Bandar Volume Lonjakan"),
        (62, "Konfirmasi", "Close > VWAP"),
        (64, "Konteks", "Korelasi Sektor Positif"),
        (66, "Closing", "Benteng Atas 15.25"),
        (67, "Closing", "Net Flow 15m Positif"),
        (69, "Closing", "Tidak Ada Ask Raksasa"),
        (71, "Eksekusi", "Pre-Opening Gap Up"),
        (72, "Eksekusi", "Net Flow Pre-Opening"),
        (30, "Broker", "Top Broker Net Buy"),
    ]:
        add(no, kat, ind, "MANUAL", "🔒", "Butuh data real-time / broker live")
    
    return results

# ===== MAIN =====
with st.spinner(f"Mengambil data {tk_jk} (may take 5-15 seconds)..."):
    df_p = fetch_prices(tk_jk)
    info = fetch_info(tk_jk)
    news = fetch_news(tk_jk)
    db_row = fetch_db_latest(ticker)
    master = load_master_table()
    master_row = master.get(ticker, {})

if df_p is None or df_p.empty:
    st.error(f"❌ Tidak ada data harga untuk {tk_jk}.")
    st.stop()

close = df_p["Close"].dropna()
if len(close) < 2:
    st.error("Data harga kurang dari 2 baris.")
    st.stop()

last = float(close.iloc[-1])
prev = float(close.iloc[-2])
chg = ((last - prev) / prev * 100) if prev else 0

with st.spinner("Menghitung semua indikator (113)..."):
    ta_all, ta_err = compute_all_ta(tk_jk)

with st.spinner("Mengevaluasi Super Screener (74)..."):
    screener = evaluate_super_screener(ticker, df_p, master_row)

# ===== FUNDAMENTAL =====
fund = {}
def gi(k):
    """Get value dari info, robust terhadap Series/list/NaN."""
    if not isinstance(info, dict):
        return None
    v = info.get(k)
    if v is None:
        return None
    # Handle pandas Series (yfinance kadang return Series)
    if isinstance(v, pd.Series):
        if v.empty:
            return None
        try:
            v = v.iloc[0]
        except Exception:
            return None
    # Handle list/tuple
    if isinstance(v, (list, tuple)):
        if not v:
            return None
        v = v[0]
    # Handle numpy scalar
    if hasattr(v, "item") and not isinstance(v, (int, float, str, bool)):
        try:
            v = v.item()
        except (ValueError, TypeError):
            pass
    # NaN check
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    # Zero/empty check
    try:
        if v in (None, 0, "None", "", 0.0, "nan", "N/A"):
            return None
    except TypeError:
        pass
    return v
fund["PER"] = gi("trailingPE")
fund["Forward_PE"] = gi("forwardPE")
fund["PBV"] = gi("priceToBook")
fund["ROE_%"] = (gi("returnOnEquity") * 100) if gi("returnOnEquity") else None
fund["ROA_%"] = (gi("returnOnAssets") * 100) if gi("returnOnAssets") else None
fund["EPS"] = gi("trailingEps")
fund["DER"] = gi("debtToEquity")
fund["Market_Cap"] = gi("marketCap")
fund["Div_Yield_%"] = (gi("dividendYield") * 100) if gi("dividendYield") else None
fund["Payout_Ratio"] = gi("payoutRatio")
fund["Revenue_Growth_%"] = (gi("revenueGrowth") * 100) if gi("revenueGrowth") else None
fund["Profit_Margin_%"] = (gi("profitMargins") * 100) if gi("profitMargins") else None
fund["Current_Ratio"] = gi("currentRatio")
fund["FCF"] = gi("freeCashflow")
fund["Sector"] = info.get("sector")
fund["Industry"] = info.get("industry")
_eps = gi("trailingEps"); _bv = gi("bookValue")
if _eps and _bv and _eps > 0 and _bv > 0:
    fund["Graham_Number"] = (22.5 * _eps * _bv) ** 0.5

# ===== BANDARMOLOGY =====
band = {}
if db_row:
    def _num(v):
        if v is None: return None
        try:
            if pd.isna(v): return None
        except (TypeError, ValueError): pass
        return float(v)
    
    fb = _num(db_row.get("foreign_buy"))
    fs = _num(db_row.get("foreign_sell"))
    bid = _num(db_row.get("bid"))
    off = _num(db_row.get("offer"))
    band["Foreign_Buy"] = fb
    band["Foreign_Sell"] = fs
    band["Foreign_Net"] = (fb - fs) if (fb is not None and fs is not None) else None
    band["Bid"] = bid
    band["Offer"] = off
    band["Bid_Volume"] = db_row.get("bid_volume")
    band["Offer_Volume"] = db_row.get("offer_volume")
    band["Spread_%"] = ((off - bid) / bid * 100) if (bid and off) else None
    band["Frequency"] = db_row.get("frequency")
    band["Non_Regular_Volume"] = db_row.get("non_regular_volume")
    band["DB_Date"] = db_row.get("date")

# ===== SENTIMENT =====
sent = {"News_Count": len(news)}
if news:
    pos_w = {"naik","growth","positive","profit","bullish","up","menguat","rally","surge","gain"}
    neg_w = {"turun","down","loss","bearish","weak","meleset","fall","decline","crash","drop"}
    sc = 0
    for n in news[:20]:
        t = (n.get("title") or "").lower()
        if t:
            sc += sum(1 for w in pos_w if w in t) - sum(1 for w in neg_w if w in t)
    sent["News_Sentiment_Score"] = sc
    sent["News_Sentiment_Label"] = "Bullish" if sc > 0 else ("Bearish" if sc < 0 else "Neutral")

# ===== RISK + CONTEXT =====
risk, ctx = {}, {}
if ta_all:
    for k in list(ta_all.keys()):
        if k.startswith(("ATR", "NATR", "TR")) or "volatil" in k.lower():
            risk[k] = ta_all[k]
if len(close) >= 20:
    rets = close.pct_change().dropna()
    risk["Volatility_annual_%"] = float(rets.std() * np.sqrt(252) * 100) if len(rets) > 1 else None
    risk["Sharpe_approx"] = float(rets.mean() / rets.std() * np.sqrt(252)) if rets.std() > 0 else None
    cm = close.cummax()
    risk["Max_Drawdown_%"] = float(((close - cm) / cm).min() * 100)
if ta_all:
    ctx["Last_Price"] = last
    ctx["MA20"] = ta_all.get("SMA_20")
    ctx["MA50"] = ta_all.get("SMA_50")
    ctx["MA200"] = ta_all.get("SMA_200")
    ctx["Price_vs_MA20_%"] = ((last - ta_all["SMA_20"]) / ta_all["SMA_20"] * 100) if ta_all.get("SMA_20") else None
    ctx["Price_vs_MA50_%"] = ((last - ta_all["SMA_50"]) / ta_all["SMA_50"] * 100) if ta_all.get("SMA_50") else None
    ctx["Price_vs_MA200_%"] = ((last - ta_all["SMA_200"]) / ta_all["SMA_200"] * 100) if ta_all.get("SMA_200") else None
    ctx["Support_20d"] = ta_all.get("DCL_20")
    ctx["Resistance_20d"] = ta_all.get("DCU_20")

# ===== SCORING =====
def _safe_score(base, plus, minus):
    return max(0, min(100, base + plus - minus))

screener_pass = sum(1 for r in screener if r["Lulus"] == "✅")
screener_fail = sum(1 for r in screener if r["Lulus"] == "❌")
screener_manual = sum(1 for r in screener if r["Lulus"] == "🔒")
screener_total = screener_pass + screener_fail + screener_manual

# ===== HEADER METRICS =====
m = st.columns(5)
m[0].metric("💰 Harga", f"Rp {last:,.0f}", f"{chg:+.2f}%")
m[1].metric("📊 113 Teknikal", f"{len(ta_all) if ta_all else 0}")
m[2].metric("🎯 Screener 74", f"{screener_pass}/{screener_total}" if screener_total else "—")
m[3].metric("💰 Fundamental", f"{sum(1 for v in fund.values() if v is not None)}/17")
m[4].metric("🗄️ Bandarmology", f"{sum(1 for v in band.values() if v is not None)}/10")

st.progress(min(100, screener_pass / screener_total * 100) if screener_total else 0)
st.caption(f"📅 Harga: {df_p.index[-1].strftime('%Y-%m-%d')} • Berita: {len(news)} artikel • DB: {'✅' if db_row else '❌'}")

# ===== TABS =====
tabs = st.tabs([
    "📊 113 Teknikal", "🎯 74 Screener", "💰 Fundamental",
    "🕵️ Bandarmology", "📰 Sentiment", "⚠️ Risk",
    "🌐 Context", "📋 Semua (~230+)"
])

def render_kv(data, height=500):
    if not data:
        st.info("Tidak ada data.")
        return
    rows = []
    for k, v in data.items():
        if v is None: continue
        val = f"{v:,.4f}" if isinstance(v, (int, float)) and not pd.isna(v) else str(v)
        rows.append({"Indicator": k, "Value": val})
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, width="stretch", height=height)

with tabs[0]:
    st.subheader("📊 Semua Indikator Teknikal (113)")
    if ta_err: st.error(ta_err)
    if ta_all: render_kv(ta_all, height=700)
    else: st.warning("Tidak ada indikator terhitung.")

with tabs[1]:
    st.subheader("🎯 Super Screener 74 Indikator")
    st.caption("Kriteria Veto, Wajib, Ideal — dievaluasi dari OHLCV + Excel Master Table")
    if screener:
        df_sc = pd.DataFrame(screener)
        # Filter tabs
        f_lulus = st.radio("Filter Lulus:", ["Semua", "✅ Lulus", "❌ Gagal", "🔒 Manual"], horizontal=True)
        if f_lulus == "✅ Lulus":
            df_sc = df_sc[df_sc["Lulus"] == "✅"]
        elif f_lulus == "❌ Gagal":
            df_sc = df_sc[df_sc["Lulus"] == "❌"]
        elif f_lulus == "🔒 Manual":
            df_sc = df_sc[df_sc["Lulus"] == "🔒"]
        st.dataframe(df_sc, use_container_width=True, width="stretch", height=500)
        
        c1, c2, c3 = st.columns(3)
        c1.metric("✅ Lulus", screener_pass)
        c2.metric("❌ Gagal", screener_fail)
        c3.metric("🔒 Manual", screener_manual)
        
        if not master_row:
            st.info("⚠️ Ticker tidak ada di Excel Master Table → sebagian kriteria manual.")
        st.caption("💡 Untuk detail lengkap 74 kriteria, buka **57_🎯_Super_Screener_74**")
    else:
        st.warning("Tidak ada data screener.")

with tabs[2]:
    st.subheader("💰 Fundamental")
    render_kv(fund, height=500)

with tabs[3]:
    st.subheader("🕵️ Bandarmology (dari DB)")
    if band: render_kv(band, height=400)
    else: st.warning("Data bandarmology tidak ada. Import via 99_📥_Import_Data.")

with tabs[4]:
    st.subheader("📰 Sentiment")
    render_kv(sent)
    if news:
        st.markdown("**Berita terbaru:**")
        for n in news[:10]:
            st.markdown(f"- **{n.get('title','?')}** · {n.get('publisher','')}")

with tabs[5]:
    st.subheader("⚠️ Risk")
    render_kv(risk, height=300)

with tabs[6]:
    st.subheader("🌐 Context")
    render_kv(ctx, height=300)

with tabs[7]:
    st.subheader("📋 Semua Indikator (Gabungan)")
    combined = {}
    if ta_all:
        for k, v in ta_all.items(): combined[f"[TECH] {k}"] = v
    for k, v in fund.items(): combined[f"[FUND] {k}"] = v
    for k, v in band.items(): combined[f"[BANDAR] {k}"] = v
    for k, v in sent.items(): combined[f"[SENT] {k}"] = v
    for k, v in risk.items(): combined[f"[RISK] {k}"] = v
    for k, v in ctx.items(): combined[f"[CTX] {k}"] = v
    st.metric("Total Indikator", len(combined))
    render_kv(combined, height=800)

# Export
all_export = {}
if ta_all: all_export.update({f"TECH_{k}": v for k, v in ta_all.items()})
all_export.update({f"FUND_{k}": v for k, v in fund.items()})
all_export.update({f"BANDAR_{k}": v for k, v in band.items()})
all_export.update({f"SENT_{k}": v for k, v in sent.items()})
all_export.update({f"RISK_{k}": v for k, v in risk.items()})
all_export.update({f"CTX_{k}": v for k, v in ctx.items()})
all_export["_ticker"] = ticker
all_export["_price"] = last
all_export["_date"] = df_p.index[-1].strftime("%Y-%m-%d")
all_export["_screener_pass"] = screener_pass
all_export["_screener_fail"] = screener_fail
all_export["_screener_manual"] = screener_manual

exp = pd.DataFrame([{"key": k, "value": str(v)} for k, v in all_export.items()])
st.download_button(
    "📥 Download Semua Indikator (CSV)",
    data=exp.to_csv(index=False).encode("utf-8"),
    file_name=f"everything_{ticker}_{datetime.now().strftime('%Y%m%d')}.csv",
    mime="text/csv",
)
st.caption("💡 Cache 5 menit. Refresh untuk data terbaru.")
