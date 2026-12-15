"""Helper untuk memanggil CLI idx-bei dari Streamlit via subprocess."""
import subprocess
import os

IDX_BIN = "/home/server/idx-bei/.venv/bin/idx"
IDX_CWD = "/home/server/idx-bei"


def run_idx(args, timeout=300):
    """Jalankan perintah idx dan kembalikan (stdout, stderr, returncode)."""
    if not os.path.exists(IDX_BIN):
        return "", f"❌ idx binary tidak ada di {IDX_BIN}", 1
    try:
        result = subprocess.run(
            [IDX_BIN] + args,
            cwd=IDX_CWD,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return "", f"⏱️ Timeout setelah {timeout} detik", 1
    except Exception as e:
        return "", f"Error: {e}", 1
