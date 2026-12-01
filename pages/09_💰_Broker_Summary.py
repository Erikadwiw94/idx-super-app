import streamlit as st
import httpx
import json
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="Broker Summary Live", page_icon="📡", layout="wide")
st.title("📡 Broker Summary (Live Data)")
st.write("Data broker summary ditarik secara *real-time* dari server `jv-idx-mcp` lokal.")

MCP_URL = "http://localhost:8000/mcp"

col1, col2 = st.columns([1, 2])
with col1:
    ticker = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()
with col2:
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    date_range = st.date_input("Pilih Rentang Periode:", value=(start_date, end_date), max_value=datetime.now())
    if len(date_range) == 2:
        start_date, end_date = date_range

st.divider()

def parse_mcp_response(response):
    text = response.text
    if "data:" in text:
        for line in reversed(text.split("\n")):
            if line.startswith("data:"):
                data_str = line[5:].strip()
                if data_str:
                    try: return json.loads(data_str)
                    except: pass
    try: return response.json()
    except: return {}

if st.button("Tarik Data Broker Summary", type="primary"):
    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")

    with st.spinner(f"Menghubungi server MCP..."):
        try:
            headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
            with httpx.Client(timeout=120.0) as client:
                init_payload = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "st", "version": "1.0"}}}
                init_resp = client.post(MCP_URL, json=init_payload, headers=headers)
                session_id = init_resp.headers.get("mcp-session-id")
                
                if not session_id:
                    st.error("Gagal terhubung: Server tidak memberikan Session ID.")
                    st.code(init_resp.text) # Tampilkan error asli
                    st.stop()

                headers["Mcp-Session-Id"] = session_id
                client.post(MCP_URL, json={"jsonrpc": "2.0", "method": "notifications/initialized"}, headers=headers)

                tool_payload = {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_broker_summary", "arguments": {"code": ticker, "start": start_str, "end": end_str}}}
                tool_resp = client.post(MCP_URL, json=tool_payload, headers=headers)
                
                # --- TAMPILKAN RAW RESPONSE UNTUK DEBUG ---
                with st.expander("Debug: Raw Response dari Server"):
                    st.write(f"Status Code: {tool_resp.status_code}")
                    st.code(tool_resp.text)

                parsed = parse_mcp_response(tool_resp)

                if "result" in parsed and "content" in parsed["result"]:
                    raw_text = parsed["result"]["content"][0]["text"]
                    try:
                        data = json.loads(raw_text)
                        st.success("✅ Data berhasil diterima!")
                        st.json(data) # Sementara tampilkan JSON mentah dulu
                    except Exception as e:
                        st.error(f"Gagal membaca JSON dari isi content: {e}")
                        st.code(raw_text)
                else:
                    st.error("Format respons dari server MCP tidak dikenali (tidak ada 'result' atau 'content').")
                    st.json(parsed)

        except Exception as e:
            st.error(f"❌ Terjadi kesalahan sistem: {e}")
