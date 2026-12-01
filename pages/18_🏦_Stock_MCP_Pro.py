import streamlit as st
import json
import asyncio
import os
import pandas as pd
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

st.set_page_config(layout="wide", page_title="Stock MCP Pro", page_icon="🏦")

st.title("🏦 Stock MCP Pro (Advanced)")
st.write("7 tools + Market Segmentation dari server stdio stock_mcp.")
st.divider()

STOCK_MCP_DIR = "/home/server/stock_mcp"
venv_python = os.path.join(STOCK_MCP_DIR, "venv", "bin", "python")
python_executable = venv_python if os.path.exists(venv_python) else "python3"

SERVER_PARAMS = StdioServerParameters(
    command=python_executable,
    args=["-m", "src.mcp_server"], 
    cwd=STOCK_MCP_DIR,
    env=None
)

async def run_mcp_tool(tool_name, arguments):
    async with stdio_client(SERVER_PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            if result.content and len(result.content) > 0:
                return result.content[0].text
            return ""

# --- UI INPUT ---
col1, col2, col3 = st.columns([2, 2, 1])
with col1:
    tool_name = st.selectbox("Tool:", ["get_technical_indicators", "get_bandarmology", "get_fundamental", "get_sentiment"])
with col2:
    ticker = st.text_input("Kode Saham:", value="BBCA").upper()
with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("🚀 Jalankan Tool", type="primary", use_container_width=True)

st.divider()

if tombol:
    with st.spinner(f"Menjalankan {tool_name} untuk {ticker}..."):
        try:
            raw_json = asyncio.run(run_mcp_tool(tool_name, {"symbol": ticker}))
            data = json.loads(raw_json)
            
            if "error" in data:
                st.error(f"Error dari server: {data['error']}")
                st.stop()

            st.success(f"✅ {tool_name} berhasil!")

            # --- FORMAT KHUSUS UNTUK TECHNICAL INDICATORS ---
            if tool_name == "get_technical_indicators":
                # Header Info
                c1, c2, c3 = st.columns(3)
                c1.metric("Symbol", data.get("symbol", "N/A"))
                c2.metric("Tanggal", data.get("date", "N/A"))
                c3.metric("Harga Saat Ini", f"Rp {data.get('current_price', 0):,.0f}")

                st.divider()

                # Tabel Indikator
                st.subheader("📊 Indikator Teknikal")
                indicators = data.get("indicators", {})
                
                # Ubah dict menjadi list of dicts untuk DataFrame
                ind_data = []
                for k, v in indicators.items():
                    # Format nama agar lebih rapi
                    name = k.replace("_", " ")
                    val = round(v, 2) if isinstance(v, (int, float)) else v
                    ind_data.append({"Indikator": name, "Nilai": val})
                
                df_ind = pd.DataFrame(ind_data)
                st.dataframe(df_ind, use_container_width=True, hide_index=True)

                st.divider()

                # Tabel Sinyal
                st.subheader("🚦 Sinyal Trading")
                signals = data.get("signals", {})
                
                sig_data = []
                for k, v in signals.items():
                    name = k.replace("_", " ").title()
                    # Beri warna pada status
                    color = "🟢" if "BULLISH" in v or "OVERSOLD" in v else "🔴" if "BEARISH" in v or "OVERBOUGHT" in v else "⚪"
                    sig_data.append({"Sinyal": name, "Status": f"{color} {v}"})
                
                df_sig = pd.DataFrame(sig_data)
                st.dataframe(df_sig, use_container_width=True, hide_index=True)

                st.divider()

                # Tabel Interpretasi
                st.subheader("🧠 Interpretasi AI")
                interpretation = data.get("interpretation", {})
                
                interp_data = [{"Aspek": k.title(), "Kesimpulan": v} for k, v in interpretation.items()]
                df_interp = pd.DataFrame(interp_data)
                st.dataframe(df_interp, use_container_width=True, hide_index=True)

            else:
                # Untuk tool lain, tampilkan sebagai JSON mentah karena strukturnya berbeda
                st.json(data)
            
            # Expander untuk melihat raw JSON jika butuh
            with st.expander("Lihat Raw JSON"):
                st.json(data)
            
        except Exception as e:
            st.error(f"Terjadi kesalahan: {e}")
            st.info("💡 Tips: Jika masih error, coba jalankan manual di terminal: 'cd /home/server/stock_mcp && ./venv/bin/python -m src.mcp_server' untuk melihat pesan error aslinya.")
