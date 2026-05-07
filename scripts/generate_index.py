#!/usr/bin/env python3
"""Regenerate papers/index.md from frontmatter of all notes."""

import sys
from pathlib import Path
from datetime import date
import frontmatter

NOTES_DIR = Path(__file__).parent.parent / "papers" / "notes"
INDEX_PATH = Path(__file__).parent.parent / "papers" / "index.md"

REQUIRED_FIELDS = {"title", "authors", "year", "status"}
STATUS_ORDER = {"read": 0, "needs-reread": 1, "reading": 2, "to-read": 3}


def parse_notes():
    entries = []
    for md_file in sorted(NOTES_DIR.glob("*.md")):
        try:
            post = frontmatter.load(md_file)
        except Exception as e:
            print(f"WARNING: could not parse {md_file.name}: {e}", file=sys.stderr)
            continue

        missing = REQUIRED_FIELDS - set(post.keys())
        if missing:
            print(
                f"WARNING: skipping {md_file.name} — missing fields: {', '.join(sorted(missing))}",
                file=sys.stderr,
            )
            continue

        entries.append({
            "title": post.get("title", ""),
            "authors": post.get("authors", ""),
            "year": post.get("year", ""),
            "status": post.get("status", ""),
            "relevance": post.get("relevance", ""),
            "tags": ", ".join(post.get("tags", []) or []),
            "date_read": post.get("date_read", "") or "",
            "ai_read": post.get("ai_read", False),
        })

    return entries


def sort_key(entry):
    status_rank = STATUS_ORDER.get(entry["status"], 99)
    if entry["status"] == "read" and entry["date_read"]:
        try:
            d = date.fromisoformat(str(entry["date_read"]))
            return (status_rank, -d.toordinal())
        except ValueError:
            pass
    return (status_rank, 0)


def render_table(entries):
    headers = ["Title", "Authors", "Year", "Status", "Relevance", "Tags", "Date Read", "AI Read"]
    sep = ["---"] * len(headers)

    rows = [headers, sep]
    for e in entries:
        ai_mark = "✓" if e["ai_read"] else ""
        rows.append([
            e["title"],
            e["authors"],
            str(e["year"]),
            e["status"],
            str(e["relevance"]) if e["relevance"] else "",
            e["tags"],
            str(e["date_read"]) if e["date_read"] else "",
            ai_mark,
        ])

    col_widths = [max(len(r[i]) for r in rows) for i in range(len(headers))]

    def fmt_row(row):
        return "| " + " | ".join(cell.ljust(col_widths[i]) for i, cell in enumerate(row)) + " |"

    lines = [fmt_row(row) for row in rows]
    # Make separator row use dashes
    lines[1] = "| " + " | ".join("-" * col_widths[i] for i in range(len(headers))) + " |"
    return "\n".join(lines)


def main():
    entries = parse_notes()

    if not entries:
        INDEX_PATH.write_text(
            "# Reading Index\n\n"
            "_No papers yet. Add a note to `papers/notes/` using the template, "
            "fill in your human notes, and run:_\n\n"
            "```bash\npython scripts/generate_index.py\n```\n"
        )
        print("No entries found. Wrote empty index.")
        return

    entries.sort(key=sort_key)
    table = render_table(entries)

    INDEX_PATH.write_text(f"# Reading Index\n\n{table}\n")
    print(f"Index updated: {len(entries)} paper(s).")


if __name__ == "__main__":
    main()
