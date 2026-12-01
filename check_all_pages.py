import glob, warnings, sys
warnings.filterwarnings("ignore")
from streamlit.testing.v1 import AppTest

pages = sorted(glob.glob("pages/*.py"))
success, failed = [], []

print(f"Memulai pengecekan {len(pages)} halaman Streamlit...\n")

for page in pages:
    if page.split("/")[-1].startswith("_"):
        continue  # skip file yang sengaja disembunyikan
    print(f"⏳ {page.split('/')[-1]} ...", end=" ", flush=True)
    try:
        at = AppTest.from_file(page, default_timeout=25)
        at.run()
        if at.exception:
            err = str(at.exception[0].value)
            print("❌ ERROR")
            failed.append((page, err))
        else:
            print("✅ OK")
            success.append(page)
    except Exception as e:
        print("❌ CRASH")
        failed.append((page, str(e)))

print("\n" + "="*60)
print("📊 RINGKASAN")
print("="*60)
print(f"Total   : {len(success) + len(failed)}")
print(f"✅ OK   : {len(success)}")
print(f"❌ Error: {len(failed)}")

if failed:
    print("\n🔍 HALAMAN YANG ERROR:")
    for i, (p, err) in enumerate(failed, 1):
        print(f"\n{i}. {p.split('/')[-1]}")
        print(f"   └─ {err[:250].strip()}")
