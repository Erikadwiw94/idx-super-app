import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import numpy as np
import pandas_ta_classic as ta
from curl_cffi import requests as curl_requests
from datetime import datetime

st.set_page_config(page_title="Super Screener 74", page_icon="🎯", layout="wide")
st.title("🎯 Super Screener 74 Indikator")
st.write("Evaluasi saham terhadap 74 kriteria (Veto / Wajib / Ideal) berdasarkan Master Table.")
st.warning("⚠️ **Info:** Indikator bertanda 🔒 **MANUAL** memerlukan data Bid/Offer/Broker/Foreign Flow yang tidak tersedia di Yahoo Finance. Silakan cek di Stockbit/RTI.")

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
        
        # LAYER 1: yf.download dengan period
        try:
            df = yf.download(f"{ticker}.JK", period="2y", interval="1d", progress=False, threads=False, session=session)
        except Exception:
            pass
        
        # LAYER 2: Ticker().history() jika kosong
        if df.empty or len(df) < 200:
            try:
                ticker_obj = yf.Ticker(f"{ticker}.JK", session=session)
                df = ticker_obj.history(period="2y", interval="1d", timeout=20)
            except Exception:
                pass
        
        # LAYER 3: yf.download dengan start/end date jika masih kosong
        if df.empty or len(df) < 200:
            try:
                from datetime import datetime as dt, timedelta
                end_date = dt.now()
                start_date = end_date - timedelta(days=730)
                df = yf.download(f"{ticker}.JK", start=start_date.strftime("%Y-%m-%d"), end=end_date.strftime("%Y-%m-%d"), interval="1d", progress=False, threads=False, session=session)
            except Exception:
                pass
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        if df.empty:
            return {"error": f"Gagal mengambil data dari Yahoo Finance untuk {ticker}. Kemungkinan IP diblokir sementara. Coba lagi 5-10 menit atau gunakan VPN."}
        
        df = df.dropna(subset=['Close'])
        
        if len(df) < 200:
            return {"error": f"Data historis hanya {len(df)} hari, kurang dari 200 hari yang dibutuhkan untuk MA200. Saham mungkin baru IPO atau data terbatas di Yahoo Finance."}
        
        df.ta.sma(length=5, append=True); df.ta.sma(length=20, append=True)
        df.ta.sma(length=50, append=True); df.ta.sma(length=60, append=True); df.ta.sma(length=200, append=True)
        df.ta.rsi(length=14, append=True); df.ta.macd(append=True); df.ta.adx(length=14, append=True)
        df.ta.bbands(length=20, append=True); df.ta.atr(length=14, append=True)
        df.ta.stoch(append=True); df.ta.cci(length=20, append=True)
        df.ta.obv(append=True); df.ta.cmf(length=20, append=True)
        df.ta.donchian(length=20, append=True); df.ta.ao(append=True)
        try:
            st_result = df.ta.supertrend()
            if isinstance(st_result, pd.DataFrame):
                for col in st_result.columns: df[col] = st_result[col]
        except: pass
        
        latest = df.iloc[-1]; prev = df.iloc[-2]; prev3 = df.iloc[-4] if len(df) >= 4 else df.iloc[0]
        results = []
        def add(no, kelompok, nama, status, passed, detail=""):
            results.append({"No": no, "Kelompok": kelompok, "Indikator": nama, "Status": status,
                            "Lulus": "✅" if passed else "❌", "Detail": detail})
        
        add(5, "Data Dasar", "Open Price > 0", "Wajib", latest['Open'] > 0, f"{latest['Open']:.0f}")
        add(8, "Data Dasar", "Close ≥ 95% High", "Wajib", latest['Close'] >= 0.95 * latest['High'], f"Close {latest['Close']:.0f} / High {latest['High']:.0f}")
        add(9, "Data Dasar", "Low > Prev Close (Ideal)", "Ideal", latest['Low'] > prev['Close'], f"Low {latest['Low']:.0f} / Prev {prev['Close']:.0f}")
        add(10, "Data Dasar", "Close > Open & > Prev", "Wajib", latest['Close'] > latest['Open'] and latest['Close'] > prev['Close'], "")
        change_pct = ((latest['Close'] - prev['Close']) / prev['Close']) * 100
        add(11, "Data Dasar", "Selisih 0-12%", "Wajib", 0 < change_pct <= 12, f"{change_pct:.2f}%")
        avg_vol_20 = df['Volume'].tail(20).mean()
        vol_ratio = latest['Volume'] / avg_vol_20 if avg_vol_20 > 0 else 0
        add(12, "Data Dasar", "Volume > Avg20 & > Kemarin", "Wajib", latest['Volume'] > avg_vol_20 and latest['Volume'] > prev['Volume'], f"{vol_ratio:.2f}x")
        add(13, "Data Dasar", "Volume < 3x Avg (Moderasi)", "Ideal", vol_ratio < 3, f"{vol_ratio:.2f}x")
        nilai_transaksi = latest['Volume'] * latest['Close']
        add(14, "Data Dasar", "Nilai Transaksi ≥ Rp 5 M", "Wajib", nilai_transaksi >= 5_000_000_000, f"Rp {nilai_transaksi/1e9:.2f} M")
        add(15, "Data Dasar", "Frekuensi ≥ 500 (Ideal)", "Ideal", True, "🔒 MANUAL")
        kenaikan_3d = ((latest['Close'] - prev3['Close']) / prev3['Close']) * 100 if prev3['Close'] > 0 else 0
        add(29, "Filter", "Tidak Overbought 3 Hari (<20%)", "Wajib", kenaikan_3d < 20, f"{kenaikan_3d:.2f}%")
        
        ma20_col = [c for c in df.columns if c.startswith('SMA_20')][0]
        ma50_col = [c for c in df.columns if c.startswith('SMA_50')][0]
        ma200_col = [c for c in df.columns if c.startswith('SMA_200')][0]
        ma5_col = [c for c in df.columns if c.startswith('SMA_5')][0]
        ma60_col = [c for c in df.columns if c.startswith('SMA_60')][0]
        ma20_val = latest[ma20_col]; ma50_val = latest[ma50_col]; ma200_val = latest[ma200_col]
        ma5_val = latest[ma5_col]; ma60_val = latest[ma60_col]
        add(38, "Trend", "Close > MA20 & MA20 naik", "Wajib", latest['Close'] > ma20_val and ma20_val > prev[ma20_col], "")
        add(39, "Trend", "MA5 > MA20 > MA60", "Wajib", ma5_val > ma20_val > ma60_val, "")
        add(40, "Trend", "MA50 > MA200", "Wajib", ma50_val > ma200_val, "")
        adx_col = [c for c in df.columns if c.startswith('ADX_')][0]
        adx_val = latest[adx_col]
        add(42, "Trend", "ADX > 20 (Ideal > 25)", "Wajib/Ideal", adx_val > 20, f"ADX {adx_val:.1f}")
        rsi_col = [c for c in df.columns if c.startswith('RSI_')][0]
        rsi_val = latest[rsi_col]
        add(54, "Momentum", "RSI 55-75", "Wajib", 55 <= rsi_val <= 75, f"RSI {rsi_val:.1f}")
        add(55, "Momentum", "RSI < 50 atau > 80 (Veto)", "Veto", not (rsi_val < 50 or rsi_val > 80), f"RSI {rsi_val:.1f}")
        macd_col = [c for c in df.columns if c.startswith('MACD_') and 'MACDs' not in c and 'MACDh' not in c][0]
        macd_sig_col = [c for c in df.columns if c.startswith('MACDs')][0]
        add(53, "Momentum", "MACD Bullish", "Wajib", latest[macd_col] > latest[macd_sig_col], "")
        stoch_k = [c for c in df.columns if c.startswith('STOCHk_')]
        stoch_d = [c for c in df.columns if c.startswith('STOCHd_')]
        if stoch_k and stoch_d:
            add(56, "Momentum", "Stochastic K > D", "Ideal", latest[stoch_k[0]] > latest[stoch_d[0]], f"K={latest[stoch_k[0]]:.1f}")
        cci_col = [c for c in df.columns if c.startswith('CCI_')]
        if cci_col: add(57, "Momentum", "CCI > +100", "Ideal", latest[cci_col[0]] > 100, f"CCI {latest[cci_col[0]]:.0f}")
        ao_col = [c for c in df.columns if c.startswith('AO_')]
        if ao_col: add(57, "Momentum", "Awesome Oscillator > 0", "Ideal", latest[ao_col[0]] > 0, "")
        try:
            psar_cols = [c for c in df.columns if 'PSAR' in c]
            if psar_cols:
                psar_long = latest.get([c for c in psar_cols if 'l' in c.lower()][0] if any('l' in c.lower() for c in psar_cols) else psar_cols[0], np.nan)
                add(50, "S&R", "Parabolic SAR di Bawah Harga", "Ideal", not pd.isna(psar_long), "")
        except: pass
        donchian_upper = [c for c in df.columns if c.startswith('DCU_')]
        if donchian_upper:
            add(49, "S&R", "Donchian Upper Breakout", "Ideal", latest['Close'] > latest[donchian_upper[0]] * 0.98, "")
        bb_upper = [c for c in df.columns if c.startswith('BBU_')]
        bb_lower = [c for c in df.columns if c.startswith('BBL_')]
        if bb_upper and bb_lower:
            bb_width = (latest[bb_upper[0]] - latest[bb_lower[0]]) / latest['Close'] * 100
            add(59, "Volatilitas", "Bollinger Bands Melebar", "Ideal", bb_width > 5, f"Width {bb_width:.2f}%")
        atr_col = [c for c in df.columns if c.startswith('ATRr_')]
        if atr_col:
            add(60, "Volatilitas", "ATR Meningkat", "Ideal", latest[atr_col[0]] > prev[atr_col[0]], "")
        obv_col = [c for c in df.columns if c.startswith('OBV')][0]
        obv_hh = latest[obv_col] > df[obv_col].tail(20).max() * 0.9
        add(63, "Konfirmasi", "OBV Higher High", "Ideal", obv_hh, "")
        cmf_col = [c for c in df.columns if c.startswith('CMF')]
        if cmf_col:
            add(63, "Konfirmasi", "Chaikin Money Flow > 0.1", "Ideal", latest[cmf_col[0]] > 0.1, f"CMF {latest[cmf_col[0]]:.2f}")
        patterns = detect_candle_patterns(df)
        any_primary = any(patterns.values())
        pattern_name = ", ".join([k.replace('_', ' ').title() for k, v in patterns.items() if v]) or "Tidak ada"
        add(51, "Candlestick", "Candlestick Bullish Primer", "Wajib/Ideal", any_primary, pattern_name)
        
        manual_items = [
            (3, "Data Dasar", "Remarks tidak X/E", "Veto"), (17, "Data Dasar", "Offer ≥ Close", "Wajib"),
            (20, "Data Dasar", "Bid Vol > Offer Vol", "Veto"), (25, "Data Dasar", "Foreign Net Buy", "Veto"),
            (26, "Data Dasar", "Non-Reg Vol < 50%", "Wajib"), (30, "Broker", "Top Broker Net Buy", "Wajib"),
            (34, "Broker", "Big Acc > Big Dist", "Veto"), (37, "Broker", "Bebas Broker Hama", "Veto"),
            (35, "Bandarmology", "Bandar Value & Movement", "Wajib"), (36, "Bandarmology", "Bandar Volume Lonjakan", "Wajib"),
            (62, "Konfirmasi", "Close > VWAP", "Wajib"), (64, "Konteks", "Korelasi Sektor Positif", "Wajib"),
            (66, "Closing", "Benteng Atas 15.25", "Veto"), (67, "Closing", "Net Flow 15m Positif", "Veto"),
            (68, "Closing", "Spread ≤ 0.5%", "Veto"), (69, "Closing", "Tidak Ada Ask Raksasa", "Veto"),
            (71, "Eksekusi", "Pre-Opening Gap Up", "Final"), (72, "Eksekusi", "Net Flow Pre-Opening", "Final"),
        ]
        for no, kel, nama, status in manual_items:
            add(no, kel, nama, status, None, "🔒 MANUAL")
        
        return {"ticker": ticker, "price": latest['Close'], "change": change_pct,
                "volume_ratio": vol_ratio, "rsi": rsi_val, "adx": adx_val, "results": results}
    except Exception as e:
        return {"error": str(e)}

# ============================================================
# UI
# ============================================================
col1, col2 = st.columns([3, 1])
with col1:
    ticker = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper().strip()
with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("🎯 Evaluasi Sekarang", type="primary", use_container_width=True)

if tombol and ticker:
    with st.spinner(f"Mengevaluasi {ticker}..."):
        result = evaluate_stock(ticker)
        
        # --- PERBAIKAN ERROR HANDLING ---
        if result is None:
            st.error("❌ Gagal mengambil data. Saham mungkin tidak ditemukan atau tidak memiliki data historis yang cukup.")
            st.stop()
        if "error" in result:
            st.error(f"❌ Gagal: {result['error']}")
            st.stop()
        
        # --- HEADER METRICS ---
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Harga", f"Rp {result['price']:,.0f}")
        c2.metric("Perubahan", f"{result['change']:+.2f}%")
        c3.metric("Vol Ratio", f"{result['volume_ratio']:.2f}x")
        c4.metric("RSI", f"{result['rsi']:.1f}")
        c5.metric("ADX", f"{result['adx']:.1f}")
        st.divider()
        
        df_res = pd.DataFrame(result['results'])
        veto_fail = len(df_res[(df_res['Status'] == 'Veto') & (df_res['Lulus'] == '❌')])
        wajib_total = len(df_res[(df_res['Status'].isin(['Wajib', 'Wajib/Ideal'])) & (df_res['Lulus'].isin(['✅', '❌']))])
        wajib_pass = len(df_res[(df_res['Status'].isin(['Wajib', 'Wajib/Ideal'])) & (df_res['Lulus'] == '✅')])
        ideal_total = len(df_res[(df_res['Status'].isin(['Ideal', 'Ideal/Wajib'])) & (df_res['Lulus'].isin(['✅', '❌']))])
        ideal_pass = len(df_res[(df_res['Status'].isin(['Ideal', 'Ideal/Wajib'])) & (df_res['Lulus'] == '✅')])
        manual_count = len(df_res[df_res['Lulus'] == '🔒 MANUAL'])
        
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
        c3.metric("Ideal Lulus", f"{ideal_pass}/{ideal_total}")
        c4.metric("Perlu Manual", f"{manual_count}")
        st.divider()
        
        tabs = st.tabs(["📋 Semua", "🔴 Veto", "🟡 Wajib", "🟢 Ideal", "🔒 Manual"])
        def style_df(df):
            def color_row(val):
                if val == '✅': return 'color: #10b981; font-weight: bold;'
                elif val == '❌': return 'color: #ef4444; font-weight: bold;'
                elif val == '🔒 MANUAL': return 'color: #f59e0b;'
                return ''
            return df.style.map(color_row, subset=['Lulus'])
        
        with tabs[0]: st.dataframe(style_df(df_res), use_container_width=True, hide_index=True)
        with tabs[1]:
            df_v = df_res[df_res['Status'] == 'Veto']
            st.dataframe(style_df(df_v), use_container_width=True, hide_index=True)
        with tabs[2]:
            df_w = df_res[df_res['Status'].isin(['Wajib', 'Wajib/Ideal'])]
            st.dataframe(style_df(df_w), use_container_width=True, hide_index=True)
        with tabs[3]:
            df_i = df_res[df_res['Status'].isin(['Ideal', 'Ideal/Wajib', 'Ideal / Filter', 'Wajib / Ideal'])]
            st.dataframe(style_df(df_i), use_container_width=True, hide_index=True)
        with tabs[4]:
            df_m = df_res[df_res['Lulus'] == '🔒 MANUAL']
            st.info("🔒 Indikator ini memerlukan data tambahan (Bid/Offer, Broker, Foreign Flow, Pre-Opening) yang tidak tersedia di Yahoo Finance.")
            st.dataframe(df_m[['No', 'Kelompok', 'Indikator', 'Status']], use_container_width=True, hide_index=True)
        
        st.divider()
        st.caption("⚠️ **Disclaimer:** Hasil ini dihitung otomatis dari data OHLCV harian. Indikator MANUAL harus diverifikasi manual di Stockbit/RTI sebelum entry. Bukan ajakan membeli.")
