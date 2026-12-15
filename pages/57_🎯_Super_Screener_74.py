import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import pandas_ta_classic as ta
from curl_cffi import requests as curl_requests
from datetime import datetime, timedelta
import os
import glob

st.set_page_config(page_title="Super Screener 74", page_icon="🎯", layout="wide")
st.title("🎯 Super Screener 74 Indikator")
st.write("Evaluasi saham terhadap 74 kriteria (Veto / Wajib / Ideal) berdasarkan Master Table.")
st.info("💡 **Info:** Indikator yang tersedia di file Excel Import Data akan diisi otomatis. Sisanya ditandai 🔒 MANUAL.")

# ============================================================
# LOAD DATA LOKAL DARI FOLDER data/ (HASIL IMPORT DATA)
# ============================================================
DATA_DIR = "/home/server/idx-super-app/data"

@st.cache_data(ttl=600)
def load_local_market_data():
    """Membaca file Excel terbaru di folder data/ dan mengubahnya jadi dict per ticker."""
    try:
        files = sorted(glob.glob(os.path.join(DATA_DIR, "*.xlsx")) + glob.glob(os.path.join(DATA_DIR, "*.xls")))
        if not files:
            return {}, None
        
        latest_file = files[-1]  # Ambil file terbaru (berdasarkan nama)
        
        # Baca semua sheet, cari sheet yang punya kolom StockCode / Kode
        xls = pd.ExcelFile(latest_file)
        df_market = None
        for sheet in xls.sheet_names:
            try:
                temp_df = pd.read_excel(latest_file, sheet_name=sheet)
                # Cari kolom kode saham (fleksibel)
                cols_lower = [str(c).lower() for c in temp_df.columns]
                if any('stockcode' in c or 'kode' in c or 'code' in c or 'ticker' in c for c in cols_lower):
                    df_market = temp_df
                    break
            except:
                continue
        
        if df_market is None:
            return {}, latest_file
        
        # Standarisasi nama kolom (jadi lowercase, tanpa spasi)
        df_market.columns = [str(c).strip().lower().replace(" ", "").replace("_", "") for c in df_market.columns]
        
        # Cari kolom ticker
        ticker_col = None
        for c in df_market.columns:
            if c in ['stockcode', 'kode', 'code', 'ticker', 'kodesaham']:
                ticker_col = c
                break
        
        if ticker_col is None:
            return {}, latest_file
        
        # Buat dictionary: { "BBCA": {row_data} }
        data_dict = {}
        for _, row in df_market.iterrows():
            code = str(row[ticker_col]).strip().upper()
            if code and code != 'NAN':
                data_dict[code] = row.to_dict()
        
        return data_dict, os.path.basename(latest_file)
    except Exception as e:
        return {}, f"Error: {e}"

LOCAL_DATA, LOCAL_FILE = load_local_market_data()
st.caption(f"🔍 DEBUG: {len(LOCAL_DATA)} ticker | file: {LOCAL_FILE}")

def safe_get(row_dict, *keys, default=None):
    """Cari nilai dari dict dengan beberapa kemungkinan nama kolom."""
    if not row_dict:
        return default
    for k in keys:
        k_clean = k.lower().replace(" ", "").replace("_", "")
        if k_clean in row_dict:
            val = row_dict[k_clean]
            if pd.notna(val):
                return val
    return default

# ============================================================
# FUNGSI EVALUASI
# ============================================================
def detect_candle_patterns(df):
    if len(df) < 3: return {"engulfing": False, "hammer": False, "marubozu": False, "morning_star": False}
    c = df.iloc[-1]; p = df.iloc[-2]; p2 = df.iloc[-3]
    body = abs(c['Close'] - c['Open'])
    total_range = c['High'] - c['Low']
    engulfing = (p['Close'] < p['Open'] and c['Close'] > c['Open'] and c['Close'] > p['Open'] and c['Open'] < p['Close'])
    lower_shadow = c['Low'] - min(c['Open'], c['Close'])
    upper_shadow = c['High'] - max(c['Open'], c['Close'])
    hammer = (lower_shadow > 2 * body and upper_shadow < body and body > 0)
    marubozu = (body > 0.9 * total_range and total_range > 0 and c['Close'] > c['Open'])
    morning_star = (p2['Close'] < p2['Open'] and abs(p['Close'] - p['Open']) < 0.3 * body and c['Close'] > c['Open'] and c['Close'] > (p2['Open'] + p2['Close']) / 2)
    return {"engulfing": engulfing, "hammer": hammer, "marubozu": marubozu, "morning_star": morning_star}

def evaluate_stock(ticker):
    try:
        session = curl_requests.Session(impersonate="chrome")
        df = pd.DataFrame()
        
        # 3 Lapis fallback (tanpa yf.Ticker)
        try:
            df = yf.download(f"{ticker}.JK", period="2y", interval="1d", progress=False, threads=False, session=session)
        except: pass
        if df.empty:
            try:
                df = yf.download(f"{ticker}.JK", period="2y", interval="1d", progress=False, threads=False)
            except: pass
        if df.empty:
            try:
                end_date = datetime.now()
                start_date = end_date - timedelta(days=730)
                end_inclusive = (end_date + timedelta(days=1)).strftime("%Y-%m-%d")
                df = yf.download(f"{ticker}.JK", start=start_date.strftime("%Y-%m-%d"), end=end_inclusive, interval="1d", progress=False, threads=False, session=session)
            except: pass
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        if df.empty:
            return {"error": f"Gagal mengambil data harga dari Yahoo Finance untuk {ticker}. Coba lagi 5-10 menit."}
        
        df = df.dropna(subset=['Close'])
        if len(df) < 200:
            return {"error": f"Data historis hanya {len(df)} hari (<200). Saham baru IPO atau data terbatas."}
        
        # --- HITUNG INDIKATOR TEKNIKAL ---
        df.ta.sma(length=5, append=True); df.ta.sma(length=20, append=True)
        df.ta.sma(length=50, append=True); df.ta.sma(length=60, append=True); df.ta.sma(length=200, append=True)
        df.ta.rsi(length=14, append=True); df.ta.macd(append=True); df.ta.adx(length=14, append=True)
        df.ta.bbands(length=20, append=True); df.ta.atr(length=14, append=True)
        df.ta.stoch(append=True); df.ta.cci(length=20, append=True)
        df.ta.obv(append=True); df.ta.cmf(length=20, append=True)
        df.ta.donchian(length=20, append=True); df.ta.ao(append=True)
        
        latest = df.iloc[-1]; prev = df.iloc[-2]; prev3 = df.iloc[-4] if len(df) >= 4 else df.iloc[0]
        
        # Ambil data lokal untuk ticker ini
        local_row = LOCAL_DATA.get(ticker, None)
        
        results = []
        def add(no, kelompok, nama, status, passed, detail=""):
            results.append({"No": no, "Kelompok": kelompok, "Indikator": nama, "Status": status,
                            "Lulus": "✅" if passed else ("❌" if passed is False else "🔒 MANUAL"), "Detail": detail})
        
        # --- DATA DASAR (dari OHLCV) ---
        add(5, "Data Dasar", "Open Price > 0", "Wajib", latest['Open'] > 0, f"{latest['Open']:.0f}")
        add(8, "Data Dasar", "Close ≥ 95% High", "Wajib", latest['Close'] >= 0.95 * latest['High'], f"C:{latest['Close']:.0f}/H:{latest['High']:.0f}")
        add(9, "Data Dasar", "Low > Prev Close (Ideal)", "Ideal", latest['Low'] > prev['Close'], "")
        add(10, "Data Dasar", "Close > Open & > Prev", "Wajib", latest['Close'] > latest['Open'] and latest['Close'] > prev['Close'], "")
        change_pct = ((latest['Close'] - prev['Close']) / prev['Close']) * 100
        add(11, "Data Dasar", "Selisih 0-12%", "Wajib", 0 < change_pct <= 12, f"{change_pct:.2f}%")
        avg_vol_20 = df['Volume'].tail(20).mean()
        vol_ratio = latest['Volume'] / avg_vol_20 if avg_vol_20 > 0 else 0
        add(12, "Data Dasar", "Volume > Avg20 & > Kemarin", "Wajib", latest['Volume'] > avg_vol_20 and latest['Volume'] > prev['Volume'], f"{vol_ratio:.2f}x")
        add(13, "Data Dasar", "Volume < 3x Avg (Moderasi)", "Ideal", vol_ratio < 3, f"{vol_ratio:.2f}x")
        nilai_transaksi = latest['Volume'] * latest['Close']
        add(14, "Data Dasar", "Nilai Transaksi ≥ Rp 5 M", "Wajib", nilai_transaksi >= 5_000_000_000, f"Rp {nilai_transaksi/1e9:.2f} M")
        
        # --- DARI DATA LOKAL (EXCEL) ---
        # 3. Remarks (X=suspend, E=ex-div)
        remarks = safe_get(local_row, "remarks", "remark", "status")
        if remarks is not None:
            remarks_str = str(remarks).upper()
            is_bad = ('X' in remarks_str) or ('E' in remarks_str and len(remarks_str) <= 3)
            add(3, "Data Dasar", "Remarks tidak X/E", "Veto", not is_bad, f"'{remarks}'")
        else:
            add(3, "Data Dasar", "Remarks tidak X/E", "Veto", None, "🔒 Tidak ada di Excel")
        
        # 15. Frekuensi
        freq = safe_get(local_row, "frequency", "freq", "frekuensi")
        if freq is not None:
            add(15, "Data Dasar", "Frekuensi ≥ 500", "Ideal", float(freq) >= 500, f"{int(freq)}")
        else:
            add(15, "Data Dasar", "Frekuensi ≥ 500", "Ideal", None, "🔒 MANUAL")
        
        # 17. Offer ≥ Close
        offer = safe_get(local_row, "offer", "offerprice", "ask")
        if offer is not None and offer > 0:
            add(17, "Data Dasar", "Offer ≥ Close", "Wajib", float(offer) >= latest['Close'], f"Offer {offer} vs Close {latest['Close']:.0f}")
        else:
            add(17, "Data Dasar", "Offer ≥ Close", "Wajib", None, "🔒 MANUAL")
        
        # 20. Bid Vol > Offer Vol
        bid_vol = safe_get(local_row, "bidvolume", "bidvol", "bid_volume")
        offer_vol = safe_get(local_row, "offervolume", "offervol", "offer_volume")
        if bid_vol is not None and offer_vol is not None:
            add(20, "Data Dasar", "Bid Vol > Offer Vol", "Veto", float(bid_vol) > float(offer_vol), f"{int(bid_vol)} vs {int(offer_vol)}")
        else:
            add(20, "Data Dasar", "Bid Vol > Offer Vol", "Veto", None, "🔒 MANUAL")
        
        # 25. Foreign Net Buy
        fbuy = safe_get(local_row, "foreignbuy", "foreign_buy", "fbuy")
        fsell = safe_get(local_row, "foreignsell", "foreign_sell", "fsell")
        if fbuy is not None and fsell is not None:
            net_foreign = float(fbuy) - float(fsell)
            add(25, "Data Dasar", "Foreign Net Buy", "Veto", net_foreign > 0, f"Net {net_foreign:+,.0f}")
        else:
            add(25, "Data Dasar", "Foreign Net Buy", "Veto", None, "🔒 MANUAL")
        
        # 68. Spread ≤ 0.5%
        bid = safe_get(local_row, "bid", "bidprice")
        if bid is not None and offer is not None and float(bid) > 0:
            spread = (float(offer) - float(bid)) / float(bid) * 100
            add(68, "Closing", "Spread ≤ 0.5%", "Veto", spread <= 0.5, f"Spread {spread:.2f}%")
        else:
            add(68, "Closing", "Spread ≤ 0.5%", "Veto", None, "🔒 MANUAL")
        
        # 29. Overbought 3 Hari
        kenaikan_3d = ((latest['Close'] - prev3['Close']) / prev3['Close']) * 100 if prev3['Close'] > 0 else 0
        add(29, "Filter", "Tidak Overbought 3 Hari (<20%)", "Wajib", kenaikan_3d < 20, f"{kenaikan_3d:.2f}%")
        
        # --- TREND ---
        ma20_col = [c for c in df.columns if c.startswith('SMA_20')][0]
        ma50_col = [c for c in df.columns if c.startswith('SMA_50')][0]
        ma200_col = [c for c in df.columns if c.startswith('SMA_200')][0]
        ma5_col = [c for c in df.columns if c.startswith('SMA_5')][0]
        ma60_col = [c for c in df.columns if c.startswith('SMA_60')][0]
        add(38, "Trend", "Close > MA20 & MA20 naik", "Wajib", latest['Close'] > latest[ma20_col] and latest[ma20_col] > prev[ma20_col], "")
        add(39, "Trend", "MA5 > MA20 > MA60", "Wajib", latest[ma5_col] > latest[ma20_col] > latest[ma60_col], "")
        add(40, "Trend", "MA50 > MA200", "Wajib", latest[ma50_col] > latest[ma200_col], "")
        adx_col = [c for c in df.columns if c.startswith('ADX_')][0]
        add(42, "Trend", "ADX > 20", "Wajib/Ideal", latest[adx_col] > 20, f"ADX {latest[adx_col]:.1f}")
        
        # --- MOMENTUM ---
        rsi_col = [c for c in df.columns if c.startswith('RSI_')][0]
        rsi_val = latest[rsi_col]
        add(54, "Momentum", "RSI 55-75", "Wajib", 55 <= rsi_val <= 75, f"RSI {rsi_val:.1f}")
        add(55, "Momentum", "RSI < 50 atau > 80 (Veto)", "Veto", not (rsi_val < 50 or rsi_val > 80), f"RSI {rsi_val:.1f}")
        macd_col = [c for c in df.columns if c.startswith('MACD_') and 'MACDs' not in c and 'MACDh' not in c][0]
        macd_sig_col = [c for c in df.columns if c.startswith('MACDs')][0]
        add(53, "Momentum", "MACD Bullish", "Wajib", latest[macd_col] > latest[macd_sig_col], "")
        
        # --- S&R ---
        donchian_upper = [c for c in df.columns if c.startswith('DCU_')]
        if donchian_upper:
            add(49, "S&R", "Donchian Upper Breakout", "Ideal", latest['Close'] > latest[donchian_upper[0]] * 0.98, "")
        
        # --- VOLATILITAS ---
        bb_upper = [c for c in df.columns if c.startswith('BBU_')]
        bb_lower = [c for c in df.columns if c.startswith('BBL_')]
        if bb_upper and bb_lower:
            bb_width = (latest[bb_upper[0]] - latest[bb_lower[0]]) / latest['Close'] * 100
            add(59, "Volatilitas", "Bollinger Bands Melebar", "Ideal", bb_width > 5, f"{bb_width:.2f}%")
        atr_col = [c for c in df.columns if c.startswith('ATRr_')]
        if atr_col:
            add(60, "Volatilitas", "ATR Meningkat", "Ideal", latest[atr_col[0]] > prev[atr_col[0]], "")
        
        # --- CANDLESTICK ---
        patterns = detect_candle_patterns(df)
        any_primary = any(patterns.values())
        pattern_name = ", ".join([k.replace('_', ' ').title() for k, v in patterns.items() if v]) or "Tidak ada"
        add(51, "Candlestick", "Candlestick Bullish Primer", "Wajib/Ideal", any_primary, pattern_name)
        
        # --- MANUAL (TIDAK ADA DI EXCEL) ---
        manual_items = [
            (26, "Data Dasar", "Non-Reg Vol < 50%", "Wajib"),
            (30, "Broker", "Top Broker Net Buy", "Wajib"),
            (34, "Broker", "Big Acc > Big Dist", "Veto"),
            (37, "Broker", "Bebas Broker Hama", "Veto"),
            (35, "Bandarmology", "Bandar Value & Movement", "Wajib"),
            (36, "Bandarmology", "Bandar Volume Lonjakan", "Wajib"),
            (62, "Konfirmasi", "Close > VWAP", "Wajib"),
            (64, "Konteks", "Korelasi Sektor Positif", "Wajib"),
            (66, "Closing", "Benteng Atas 15.25", "Veto"),
            (67, "Closing", "Net Flow 15m Positif", "Veto"),
            (69, "Closing", "Tidak Ada Ask Raksasa", "Veto"),
            (71, "Eksekusi", "Pre-Opening Gap Up", "Final"),
            (72, "Eksekusi", "Net Flow Pre-Opening", "Final"),
        ]
        for no, kel, nama, status in manual_items:
            add(no, kel, nama, status, None, "🔒 Butuh Data Real-time")
        
        return {"ticker": ticker, "price": latest['Close'], "change": change_pct,
                "volume_ratio": vol_ratio, "rsi": rsi_val, "adx": latest[adx_col], 
                "results": results, "local_file": LOCAL_FILE, "has_local": local_row is not None}
    except Exception as e:
        return {"error": str(e)}

# ============================================================
# UI
# ============================================================
# Tampilkan status data lokal
if LOCAL_FILE and not LOCAL_FILE.startswith("Error"):
    st.success(f"✅ Data lokal dimuat: **{LOCAL_FILE}** ({len(LOCAL_DATA)} saham)")
else:
    st.warning(f"⚠️ Data lokal tidak tersedia atau kosong. Unggah file Excel via menu **📥 Import Data** agar indikator Foreign Flow & Bid/Offer bisa diisi otomatis. (Info: {LOCAL_FILE})")

col1, col2 = st.columns([3, 1])
with col1:
    ticker = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper().strip()
with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("🎯 Evaluasi Sekarang", type="primary", width="stretch")

if tombol and ticker:
    with st.spinner(f"Mengevaluasi {ticker}..."):
        result = evaluate_stock(ticker)
        
        if result is None or "error" in result:
            st.error(f"❌ Gagal: {result.get('error', 'Unknown') if result else 'Tidak ada respons'}")
            st.stop()
        
        # Info sumber data
        if result.get("has_local"):
            st.info(f"📊 Data harga dari Yahoo Finance + Data Bid/Offer/Foreign dari **{result['local_file']}**")
        else:
            st.warning(f"⚠️ Saham **{ticker}** tidak ditemukan di file Excel lokal. Indikator Bid/Offer/Foreign tetap MANUAL.")
        
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Harga", f"Rp {result['price']:,.0f}")
        c2.metric("Perubahan", f"{result['change']:+.2f}%")
        c3.metric("Vol Ratio", f"{result['volume_ratio']:.2f}x")
        c4.metric("RSI", f"{result['rsi']:.1f}")
        c5.metric("ADX", f"{result['adx']:.1f}")
        st.divider()
        
        df_res = pd.DataFrame(result['results'])
        veto_fail = len(df_res[(df_res['Status'] == 'Veto') & (df_res['Lulus'] == '❌')])
        veto_total = len(df_res[(df_res['Status'] == 'Veto') & (df_res['Lulus'].isin(['✅', '❌']))])
        wajib_total = len(df_res[(df_res['Status'].isin(['Wajib', 'Wajib/Ideal'])) & (df_res['Lulus'].isin(['✅', '❌']))])
        wajib_pass = len(df_res[(df_res['Status'].isin(['Wajib', 'Wajib/Ideal'])) & (df_res['Lulus'] == '✅')])
        manual_count = len(df_res[df_res['Lulus'] == '🔒 MANUAL'])
        filled_from_excel = len(df_res[(df_res['Lulus'].isin(['✅', '❌'])) & (df_res['Status'].isin(['Veto', 'Wajib', 'Wajib/Ideal']))]) - (wajib_pass + (veto_total - veto_fail - (0 if veto_fail==0 else veto_fail)))
        
        if veto_fail > 0:
            verdict = "❌ SKIP (VETO GAGAL)"; verdict_color = "#ef4444"
            recommendation = "Ada kriteria VETO yang gagal. Saham ini sebaiknya dilewati."
        elif wajib_total > 0 and wajib_pass / wajib_total >= 0.8:
            verdict = "🚀 STRONG BUY (LAYAK)"; verdict_color = "#10b981"
            recommendation = "Mayoritas kriteria WAJIB lulus. Kandidat kuat jika data manual juga mendukung."
        elif wajib_total > 0 and wajib_pass / wajib_total >= 0.6:
            verdict = "✅ BUY (CUKUP LAYAK)"; verdict_color = "#f59e0b"
            recommendation = "Sebagian besar WAJIB lulus. Perlu verifikasi data manual sebelum entry."
        else:
            verdict = "⚠️ WATCH (BELUM LAYAK)"; verdict_color = "#3b82f6"
            recommendation = "Banyak kriteria WAJIB gagal. Tunggu setup yang lebih baik."
        
        st.markdown(f"""
        <div style="background: {verdict_color}; padding: 20px; border-radius: 10px; color: white; margin-bottom: 20px;">
            <h2 style="margin: 0; color: white;">{verdict}</h2>
            <p style="margin: 10px 0 0 0; color: white;">{recommendation}</p>
        </div>
        """, unsafe_allow_html=True)
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Veto Gagal", f"{veto_fail}", delta_color="inverse")
        c2.metric("Wajib Lulus", f"{wajib_pass}/{wajib_total}")
        c3.metric("Bisa Diisi Excel", f"{len(df_res[df_res['Lulus'].isin(['✅','❌'])])} dari {len(df_res)}")
        c4.metric("Tetap Manual", f"{manual_count}")
        st.divider()
        
        tabs = st.tabs(["📋 Semua", "🔴 Veto", "🟡 Wajib", "🟢 Ideal", "🔒 Manual"])
        def style_df(df):
            def color_row(val):
                if val == '✅': return 'color: #10b981; font-weight: bold;'
                elif val == '❌': return 'color: #ef4444; font-weight: bold;'
                elif val == '🔒 MANUAL': return 'color: #f59e0b;'
                return ''
            return df.style.map(color_row, subset=['Lulus'])
        
        with tabs[0]: st.dataframe(style_df(df_res), width="stretch", hide_index=True)
        with tabs[1]:
            df_v = df_res[df_res['Status'] == 'Veto']
            st.dataframe(style_df(df_v), width="stretch", hide_index=True)
        with tabs[2]:
            df_w = df_res[df_res['Status'].isin(['Wajib', 'Wajib/Ideal'])]
            st.dataframe(style_df(df_w), width="stretch", hide_index=True)
        with tabs[3]:
            df_i = df_res[df_res['Status'].isin(['Ideal', 'Ideal/Wajib', 'Ideal / Filter', 'Wajib / Ideal'])]
            st.dataframe(style_df(df_i), width="stretch", hide_index=True)
        with tabs[4]:
            df_m = df_res[df_res['Lulus'] == '🔒 MANUAL']
            st.info("🔒 Indikator ini tidak bisa diisi dari Excel IDX standar. Perlu data real-time (Stockbit/RTI).")
            st.dataframe(df_m[['No', 'Kelompok', 'Indikator', 'Status']], width="stretch", hide_index=True)
        
        st.caption("⚠️ **Disclaimer:** Hasil dihitung otomatis. Data Bid/Offer/Foreign diambil dari file Excel lokal (jika tersedia). Indikator bertanda 🔒 harus dicek manual.")
