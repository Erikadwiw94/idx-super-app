import os
import sys
import re
import ast
import importlib.util

PAGES_DIR = "pages"
pages = sorted([f for f in os.listdir(PAGES_DIR) if f.endswith(".py")])

print("=" * 60)
print("🔍 CEK KESEHATAN SEMUA HALAMAN STREAMLIT")
print("=" * 60)

error_pages = []
ok_pages = []
missing_libs = {}

for p in pages:
    filepath = os.path.join(PAGES_DIR, p)
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        
        # 1. Cek Sintaks
        try:
            tree = ast.parse(content)
        except SyntaxError as e:
            error_pages.append((p, f"SyntaxError: line {e.lineno} - {e.msg}"))
            continue
        
        # 2. Cek Import (Library)
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names: imports.add(n.name.split('.')[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module: imports.add(node.module.split('.')[0])
        
        ignore = ['streamlit', 'os', 'sys', 're', 'json', 'time', 'datetime', 'asyncio', 'subprocess', 'math', 'random', 'collections', 'typing', 'pathlib']
        for lib in imports:
            if lib in ignore or lib.startswith('_'): continue
            if importlib.util.find_spec(lib) is None:
                missing_libs.setdefault(p, []).append(lib)
                
        ok_pages.append(p)
        
    except Exception as e:
        error_pages.append((p, f"Error reading file: {str(e)}"))

# --- TAMPILKAN HASIL ---
print(f"\n✅ Halaman OK (Sintaks valid): {len(ok_pages)}")
print(f"❌ Halaman Error: {len(error_pages)}\n")

if error_pages:
    print("--- ❌ DAFTAR HALAMAN ERROR ---")
    for p, err in error_pages:
        print(f"  🔴 {p}\n     └─ {err}")
    print()

if missing_libs:
    print("--- ⚠️  LIBRARY KURANG (Perlu pip install) ---")
    for p, libs in missing_libs.items():
        print(f"  🟡 {p}\n     └─ Butuh: {', '.join(libs)}")
    print()
else:
    print("✅ Semua library yang dibutuhkan sudah terinstall!\n")

# --- CEK PORT/SERVICE ---
print("--- 🌐 STATUS SERVICE (PORT) ---")
ports = {
    "Streamlit Utama (8502)": 8502,
    "Quant Research (8507)": 8507,
    "Stock Analyst (8503)": 8503,
    "BOZ NextJS (21526)": 21526,
    "IDX-UI (5173)": 5173,
    "jv-idx-mcp (8000)": 8000,
    "Saftrade (N/A)": None,
    "Sentimeter BE (3001)": 3001,
    "Sentimeter FE (3000)": 3000,
    "IDX-API (52060)": 52060,
    "Auto News (3131)": 3131,
}
import socket
for name, port in ports.items():
    if port is None:
        print(f"  ⚪ {name}: N/A (CLI only)")
        continue
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=0.5):
            print(f"  🟢 {name}: ONLINE")
    except:
        print(f"  🔴 {name}: OFFLINE")

print("\n" + "=" * 60)
print("✅ PENGECEKAN SELESAI")
print("=" * 60)
