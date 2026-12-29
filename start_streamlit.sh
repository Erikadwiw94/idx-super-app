#!/bin/bash
# Wrapper untuk start Streamlit dengan .NET env var

cd /home/server/idx-super-app || exit 1
source venv/bin/activate

# Force .NET env var — penting untuk stock-indicators
export DOTNET_ROOT=/root/.dotnet
export PATH=/root/.dotnet:/root/.dotnet/tools:$PATH

# Verify .NET ada sebelum start
if ! command -v dotnet &>/dev/null; then
    echo "⚠️  dotnet not found in PATH — stock-indicators akan error"
fi

exec streamlit run app.py --server.port 8501 --server.address 0.0.0.0
