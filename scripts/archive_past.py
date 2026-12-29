#!/usr/bin/env python3
"""Move scheduled blocks into Past on the day after their end date in Tokyo.

Wrap each complete entry in <!-- scheduled --> ... <!-- /scheduled -->,
with one <!-- ends: YYYY-MM-DD --> line inside it. Keep <!-- past --> just
after the Past heading. Run with --dry-run to preview changes.
"""
import datetime
import re
import sys
import zoneinfo
from pathlib import Path

ENTRY = re.compile(r"<!-- scheduled -->(.*?)<!-- /scheduled -->", re.S)
END = re.compile(r"<!-- ends: (\d{4}-\d{2}-\d{2}) -->")
PAST = "<!-- past -->"
PAGES = [Path(lang) / name for lang in (".", "ja")
         for name in ("exhibitions.html", "workshops.html")]


def archive(source, today, path):
    if source.count(PAST) != 1:
        raise ValueError(f"{path}: expected one Past marker")
    current, past = source.split(PAST)
    moved = []

    def move(match):
        entry = match.group(1)
        date, = END.findall(entry)
        if datetime.date.fromisoformat(date) >= today:
            return match.group()
        moved.append((date, END.sub("", entry).strip()))
        return ""

    current = ENTRY.sub(move, current)
    if not moved:
        return source
    if not ENTRY.search(current):
        if path.name == "workshops.html":
            current = re.sub(r'<h2 id="(?:upcoming|近日開催)">.*?</h2>\s*', '', current)
        else:
            news = '<a href="https://www.instagram.com/threespacetokyo/">@threespacetokyo</a>'
            text = (f"今後の展覧会は近日お知らせします。最新情報は{news}をご覧ください。"
                    if path.parent.name == "ja" else
                    f"No upcoming exhibitions announced yet — follow {news} for news.")
            current = current.replace("</h2>", f"</h2>\n<p>{text}</p>", 1)
    entries = "\n\n".join(item for _, item in sorted(moved, key=lambda p: p[0], reverse=True))
    return current + PAST + "\n\n" + entries + past


if __name__ == "__main__":
    today = datetime.datetime.now(zoneinfo.ZoneInfo("Asia/Tokyo")).date()
    for path in PAGES:
        original = path.read_text(encoding="utf-8")
        updated = archive(original, today, path)
        if updated != original:
            print(f"{path}: moving finished entries")
            if "--dry-run" not in sys.argv:
                path.write_text(updated, encoding="utf-8")
