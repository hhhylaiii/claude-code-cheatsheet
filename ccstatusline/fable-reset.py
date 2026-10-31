import json
import os
import sys
from datetime import datetime, timezone

CACHE = os.path.expanduser('~/.cache/ccstatusline/usage.json')

try:
    with open(CACHE, encoding='utf-8') as f:
        data = json.load(f)
    reset_at = data.get('fableResetAt') or data.get('weeklyResetAt')
    remaining = (datetime.fromisoformat(reset_at) - datetime.now(timezone.utc)).total_seconds()
except Exception:
    sys.exit(0)

total_minutes = max(0, int(remaining // 60))
days, rest = divmod(total_minutes, 24 * 60)
hours, minutes = divmod(rest, 60)
parts = [f'{v}{u}' for v, u in ((days, 'd'), (hours, 'h'), (minutes, 'm')) if v]
sys.stdout.write(''.join(parts) or '0m')
