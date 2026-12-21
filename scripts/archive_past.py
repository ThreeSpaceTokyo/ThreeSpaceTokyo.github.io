#!/usr/bin/env python3
"""Move finished exhibitions / events into the "Past" section of the listing pages.

How it works
------------
Each entry in an "Ongoing & Upcoming"-type section carries a hidden end-date marker
on the line right after its ### heading:

    ### OPEN — Rikako Otani (2026)
    <!-- ends: 2026-12-20 -->

Once that date is over (Tokyo time), the entry is moved to the top of the "Past"
section and the marker is removed. Entries without a marker are left alone (and
listed as a warning), so nothing is moved by accident.

The text itself is not rewritten - change the wording to past tense by hand when
you get to it. Run with --dry-run to see what would move.
"""
import re, sys, datetime, zoneinfo

PAGES = [
    # file, titles of the Past section (EN/JA), placeholder when the first section empties
    ("exhibitions.md",    "## Past",               "*No upcoming exhibitions announced yet — follow [@threespacetokyo](https://www.instagram.com/threespacetokyo/) for news.*"),
    ("ja/exhibitions.md", "## 過去の展覧会",         "*今後の展覧会は近日お知らせします。最新情報は[@threespacetokyo](https://www.instagram.com/threespacetokyo/)をご覧ください。*"),
    ("workshops.md",      "## Past",               None),
    ("ja/workshops.md",   "## 過去のワークショップ", None),
]
MARK = re.compile(r"^<!--\s*ends:\s*(\d{4}-\d{2}-\d{2})\s*-->[ \t]*\n?", re.M)

def split_entries(block):
    """Split a section body into (preamble, [entry, ...]) where entries start at ### lines."""
    parts = re.split(r"(?m)^(?=### )", block)
    pre = parts[0]
    return pre, [p for p in parts[1:] if p.strip()]

LIST_MARK = re.compile(r"^- .*<!--\s*ends:\s*(\d{4}-\d{2}-\d{2})\s*-->[ \t]*\n", re.M)

def prune_list_lines(text, today):
    """Drop program-list bullet lines whose inline end date has passed."""
    removed = []
    def sub(m):
        if datetime.date.fromisoformat(m.group(1)) < today:
            removed.append(m.group(0).strip()); return ""
        return m.group(0)
    return LIST_MARK.sub(sub, text), removed

def process(path, past_title, placeholder, today, dry):
    src = open(path, encoding="utf-8").read()
    src, pruned = prune_list_lines(src, today)
    for l in pruned: print(f"{path}: removed from program list: {l[:70]}")
    fm_end = src.index("\n---", 3) + 4
    fm, body = src[:fm_end], src[fm_end:]
    # sections at level 2
    pieces = re.split(r"(?m)^(?=## )", body)
    head, sections = pieces[0], pieces[1:]
    past_i = next((i for i, s in enumerate(sections) if s.split("\n", 1)[0].strip() == past_title), None)
    if past_i is None:
        print(f"{path}: no '{past_title}' section, skipped"); return False
    moved, warn = [], []
    for i in range(past_i):
        pre, entries = split_entries(sections[i])
        keep = []
        for e in entries:
            m = MARK.search(e)
            if not m:
                warn.append(e.split("\n", 1)[0].strip()); keep.append(e); continue
            end = datetime.date.fromisoformat(m.group(1))
            if end < today:
                moved.append((end, MARK.sub("", e).replace("\n\n\n\n", "\n\n\n").lstrip("\n")))
            else:
                keep.append(e)
        if not keep and i == 0 and placeholder:
            sections[i] = pre.rstrip("\n") + "\n\n" + placeholder + "\n\n"
        else:
            sections[i] = pre + "".join(keep)
    # drop secondary sections (e.g. "## Upcoming") that became empty
    sections = [s for i, s in enumerate(sections[:past_i]) if i == 0 or split_entries(s)[1]] + sections[past_i:]
    past_i = len([s for s in sections if s.split("\n", 1)[0].strip() != past_title and sections.index(s) < sections.index(next(x for x in sections if x.split("\n",1)[0].strip()==past_title))])
    for h in warn: print(f"{path}: no end-date marker, left in place: {h}")
    if not moved:
        if pruned and not dry:
            out = fm + head + "".join(sections)
            open(path, "w", encoding="utf-8").write(out)
        print(f"{path}: nothing to move"); return bool(pruned)
    moved.sort(key=lambda t: t[0], reverse=True)          # latest end date first
    for end, e in moved: print(f"{path}: -> Past: {e.split(chr(10),1)[0].strip()} (ended {end})")
    ppre, pentries = split_entries(sections[past_i])
    sections[past_i] = ppre.rstrip("\n") + "\n\n" + "".join(e.rstrip("\n") + "\n\n\n" for _, e in moved) + "".join(pentries)
    out = fm + head + "".join(sections)
    out = re.sub(r"\n{4,}", "\n\n\n", out).rstrip("\n") + "\n"
    if not dry:
        open(path, "w", encoding="utf-8").write(out)
    return True

if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    today = datetime.datetime.now(zoneinfo.ZoneInfo("Asia/Tokyo")).date()
    changed = False
    for path, past_title, placeholder in PAGES:
        try:
            changed |= process(path, past_title, placeholder, today, dry)
        except Exception as ex:  # never let one page break the others
            print(f"{path}: ERROR {ex}")
    print("changed" if changed else "no change")
