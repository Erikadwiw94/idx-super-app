import streamlit as st
import httpx
import json
import pandas as pd
import plotly.graph_objects as go
from datetime import date, datetime

st.set_page_config(page_title="Maverick MCP", page_icon="🦅", layout="wide")
st.title("🦅 Maverick MCP (Dynamic Tools)")
st.write("Menampilkan seluruh tools dari server `maverick-mcp` (Port 8003) secara dinamis.")
st.divider()

MCP_URL = "http://localhost:8000/mcp"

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

def init_mcp_session():
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    with httpx.Client(timeout=30.0) as client:
        init_payload = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                                   "clientInfo": {"name": "streamlit-client", "version": "1.0.0"}}}
        init_resp = client.post(MCP_URL, json=init_payload, headers=headers)
        session_id = init_resp.headers.get("mcp-session-id")
        if not session_id: return None, headers
        headers["Mcp-Session-Id"] = session_id
        client.post(MCP_URL, json={"jsonrpc": "2.0", "method": "notifications/initialized"}, headers=headers)
        return session_id, headers

@st.cache_data(ttl=60)
def get_tools_list():
    session_id, headers = init_mcp_session()
    if not session_id: return None, []
    with httpx.Client(timeout=30.0) as client:
        list_resp = client.post(MCP_URL, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, headers=headers)
        parsed = parse_mcp_response(list_resp)
        return session_id, parsed.get("result", {}).get("tools", [])

with st.spinner("Menghubungi server Maverick untuk mengambil daftar tools..."):
    session_id, tools_list = get_tools_list()

if not session_id:
    st.error("❌ Gagal terhubung ke server Maverick MCP. Pastikan Docker/server di Port 8003 menyala.")
    st.stop()

if not tools_list:
    st.warning("⚠️ Server terhubung, tetapi tidak ada tool yang dikembalikan.")
    st.stop()

# --- BANNER SUKSES (Seperti di gambar) ---
st.success(f"Berhasil memuat **{len(tools_list)} Tools** dari server Maverick!", icon="✅")

# --- PEMILIHAN TOOL ---
tool_names = [t.get("name", "unknown") for t in tools_list]
selected_tool_name = st.selectbox("Pilih Tool:", tool_names)
selected_tool = next((t for t in tools_list if t.get("name") == selected_tool_name), None)

if selected_tool:
    st.info(f"**Deskripsi:** {selected_tool.get('description', 'Tidak ada deskripsi.')}")
    
    input_schema = selected_tool.get("inputSchema", {})
    if not input_schema and "parameters" in selected_tool:
        input_schema = selected_tool["parameters"]
        
    props = input_schema.get("properties", {})
    required_params = input_schema.get("required", [])

    # --- 1. TABEL PARAMETER ---
    st.markdown("### 📝 Parameter yang Dibutuhkan")
    if props:
        schema_rows = []
        for k, v in props.items():
            tipe = v.get("type", "")
            if "anyOf" in v:
                tipe = " | ".join([t.get("type") for t in v["anyOf"] if isinstance(t, dict)])
            desc = v.get("description", "-")
            wajib = "✅ Ya" if k in required_params else "❌ Tidak"
            schema_rows.append({"Parameter": k, "Tipe": tipe, "Wajib?": wajib, "Deskripsi": desc})
        
        st.dataframe(pd.DataFrame(schema_rows), hide_index=True, use_container_width=True)
    else:
        st.info("Tool ini tidak membutuhkan parameter khusus.")

    # --- 2. FORM INPUT PARAMETER ---
    st.markdown("### ⚙️ Input Parameter")
    with st.form("tool_form"):
        form_inputs = {}
        
        if not props:
            st.write("Tidak ada input yang diperlukan.")
        else:
            # Menggunakan kolom agar form rapi
            cols = st.columns(min(len(props), 3))
            idx = 0
            
            for k, v in props.items():
                with cols[idx % len(cols)]:
                    k_lower = k.lower()
                    tipe = v.get("type", "")
                    if "anyOf" in v:
                        types = [t.get("type") for t in v["anyOf"] if isinstance(t, dict)]
                        tipe = "string" if "string" in types else types[0]
                    
                    # Input Tanggal (Popup Kalender)
                    if tipe == "string" and ("date" in k_lower or "start" in k_lower or "end" in k_lower):
                        default_val = datetime.today().date()
                        if "start" in k_lower: default_val = date(2024, 1, 1)
                        elif "end" in k_lower: default_val = date(2024, 1, 10)
                        date_val = st.date_input(f"{k}", value=default_val)
                        form_inputs[k] = date_val.strftime("%Y-%m-%d")
                        
                    # Input Angka
                    elif tipe in ["integer", "number"]:
                        val = st.number_input(f"{k}", value=0.0 if tipe == "number" else 0)
                        form_inputs[k] = val
                        
                    # Input Boolean
                    elif tipe == "boolean":
                        val = st.checkbox(f"{k}")
                        form_inputs[k] = val
                        
                    # Input Teks
                    else:
                        default_text = "BBCA" if k_lower in ["ticker", "symbol", "code"] else ""
                        val = st.text_input(f"{k}", value=default_text)
                        form_inputs[k] = val
                    
                    idx += 1
            
        submit = st.form_submit_button("🚀 Jalankan Tool", type="primary", use_container_width=True)

    # --- 3. HASIL EKSEKUSI ---
    if submit:
        with st.spinner(f"Menjalankan `{selected_tool_name}`..."):
            try:
                exec_session_id, exec_headers = init_mcp_session()
                if not exec_session_id:
                    st.error("Gagal membuat sesi baru ke server Maverick.")
                    st.stop()

                tool_payload = {
                    "jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": selected_tool_name, "arguments": form_inputs}
                }
                with httpx.Client(timeout=120.0) as client:
                    tool_resp = client.post(MCP_URL, json=tool_payload, headers=exec_headers)
                    parsed = parse_mcp_response(tool_resp)

                if "result" in parsed and "content" in parsed["result"]:
                    content = parsed["result"]["content"][0].get("text", "")
                    try:
                        final_data = json.loads(content)
                        
                        st.divider()
                        if isinstance(final_data, dict) and final_data.get("status") == "error":
                            st.error(f"❌ Server Error: {final_data.get('error')}")
                        
                        # Render Tabel & Grafik
                        elif isinstance(final_data, dict) and "columns" in final_data and "data" in final_data and "index" in final_data:
                            st.success("✅ Berhasil mengambil data tabular!")
                            df = pd.DataFrame(data=final_data["data"], columns=final_data["columns"], index=final_data["index"])
                            
                            try: df.index = pd.to_datetime(df.index)
                            except: pass
                            
                            if 'Close' in df.columns:
                                st.markdown(f"### 📈 Grafik Pergerakan Harga ({form_inputs.get('ticker', '')})")
                                fig = go.Figure()
                                fig.add_trace(go.Scatter(x=df.index, y=df['Close'], mode='lines', name='Close Price', line=dict(color='blue')))
                                fig.update_layout(height=400, margin=dict(l=0, r=0, t=30, b=0), xaxis_rangeslider_visible=False)
                                st.plotly_chart(fig, use_container_width=True)
                            
                            st.markdown("### 📋 Tabel Data")
                            st.dataframe(df, use_container_width=True)
                            
                        else:
                            st.success("✅ Berhasil!")
                            st.json(final_data)
                            
                    except Exception:
                        st.divider()
                        st.markdown(content)
                else:
                    st.divider()
                    st.json(parsed)

            except Exception as e:
                st.error(f"❌ Terjadi kesalahan koneksi: {e}")
