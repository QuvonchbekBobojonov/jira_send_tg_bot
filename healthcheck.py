"""Docker HEALTHCHECK uchun: oxirgi muvaffaqiyatli tekshiruv yaqindami?

health.txt'dagi vaqt belgisi tekshirish intervalining 3 baravaridan
ko'p eskirgan bo'lsa, konteyner 'unhealthy' deb belgilanadi (exit 1).
"""

import os
import sys
import time
from pathlib import Path

STATE_DIR = Path(os.environ.get("STATE_DIR", Path(__file__).resolve().parent))
HEALTH_FILE = STATE_DIR / "health.txt"

interval = int(os.environ.get("CHECK_INTERVAL_MINUTES", "5")) * 60
max_age = interval * 3 + 60  # 3 sikl + zapas

try:
    last = int(HEALTH_FILE.read_text(encoding="utf-8").strip())
except (OSError, ValueError):
    print("health.txt topilmadi yoki noto'g'ri")
    sys.exit(1)

age = int(time.time()) - last
if age > max_age:
    print(f"Oxirgi tekshiruv {age}s oldin — juda eski (max {max_age}s)")
    sys.exit(1)

print(f"Sog'lom (oxirgi tekshiruv {age}s oldin)")
sys.exit(0)
