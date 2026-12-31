"""Append a confirmation next to the script."""
from datetime import datetime
from pathlib import Path

with Path(__file__).with_name("tapdeck-demo.log").open("a", encoding="utf-8") as log:
    print(datetime.now().isoformat(timespec="seconds"), "Python OK", file=log)
