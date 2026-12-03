#!/usr/bin/env python3
"""Update monthly daily-log markdown file and README status block."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parent.parent
LOGS_DIR = ROOT / "logs"
README_PATH = ROOT / "README.md"

IST = timezone(timedelta(hours=5, minutes=30))
START_MARKER = "<!-- DAILY-STATUS:START -->"
END_MARKER = "<!-- DAILY-STATUS:END -->"


def count_logged_days(logs_dir: Path) -> int:
    if not logs_dir.exists():
        return 0
    dates: set[str] = set()
    pattern = re.compile(r"^## (\d{4}-\d{2}-\d{2})\b", re.MULTILINE)
    for path in logs_dir.glob("*.md"):
        dates.update(pattern.findall(path.read_text(encoding="utf-8")))
    return len(dates)


def update_readme(latest_date: str, latest_ist: str, total_days: int) -> None:
    content = README_PATH.read_text(encoding="utf-8")
    new_block = (
        f"{START_MARKER}\n"
        f"- **Last check-in:** `{latest_date}` ({latest_ist})\n"
        f"- **Total days logged:** {total_days}\n"
        f"{END_MARKER}"
    )
    pattern = re.compile(
        f"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError("Status markers not found in README.md")
    README_PATH.write_text(pattern.sub(new_block, content), encoding="utf-8")


def main() -> None:
    now_utc = datetime.now(timezone.utc)
    now_ist = now_utc.astimezone(IST)
    today_str = now_utc.strftime("%Y-%m-%d")
    month_str = now_utc.strftime("%Y-%m")
    ist_str = now_ist.strftime("%Y-%m-%d %H:%M IST")
    utc_str = now_utc.strftime("%Y-%m-%d %H:%M UTC")
    trigger = os.environ.get("GITHUB_EVENT_NAME", "manual")

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / f"{month_str}.md"
    if not log_file.exists():
        log_file.write_text(f"# Daily Log — {month_str}\n\n", encoding="utf-8")

    existing = log_file.read_text(encoding="utf-8")
    entry_header = f"## {today_str}"
    if entry_header in existing:
        print(f"Entry for {today_str} already exists in {log_file.name}; skipping.")
        return

    entry = f"{entry_header}\n- Checked in at `{ist_str}` (`{utc_str}`) via `{trigger}`.\n\n"
    log_file.write_text(existing + entry, encoding="utf-8")

    total_days = count_logged_days(LOGS_DIR)
    update_readme(today_str, ist_str, total_days)
    print(f"Logged {today_str} in {log_file.name} (total days: {total_days}).")


if __name__ == "__main__":
    main()
