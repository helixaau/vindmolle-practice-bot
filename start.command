#!/bin/sh
# Double-click to start the practice bot, then open http://127.0.0.1:8765
cd "$(dirname "$0")"
(sleep 2 && open http://127.0.0.1:8765) &
python3 app.py
