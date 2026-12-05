#!/bin/bash
cd /home/server/idx_dataset
source venv/bin/activate 2>/dev/null
nohup streamlit run streamlit_app.py --server.port 8510 --server.address 0.0.0.0 > /home/server/idx-super-app/idx_dataset.log 2>&1 &
echo "✅ idx_dataset dinyalakan di port 8510"
