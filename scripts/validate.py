#!/usr/bin/env python3
"""Validate frontmatter fields in paper notes. Run standalone or as a pre-commit hook."""

import sys
from pathlib import Path
from datetime import date
import frontmatter

NOTES_DIR = Path(__file__).parent.parent / "papers" / "notes"

VALID_STATUSES = {"to-read", "reading", "read", "needs-reread"}


def validate_file(path: Path) -> list[str]:
    errors = []
    try:
        post = frontmatter.load(path)
    except Exception as e:
        return [f"could not parse frontmatter: {e}"]

    # status
    status = post.get("status")
    if status and status not in VALID_STATUSES:
        errors.append(f"invalid status '{status}' — must be one of: {', '.join(sorted(VALID_STATUSES))}")

    # date_read
    date_read = post.get("date_read")
    if date_read:
        try:
            date.fromisoformat(str(date_read))
        except ValueError:
            errors.append(f"invalid date_read '{date_read}' — must be YYYY-MM-DD")

    # date_read required if status is read or needs-reread
    if status in {"read", "needs-reread"} and not date_read:
        errors.append(f"date_read is required when status is '{status}'")

    return errors


def main():
    paths = [Path(p) for p in sys.argv[1:]] if len(sys.argv) > 1 else sorted(NOTES_DIR.glob("*.md"))

    failed = False
    for path in paths:
        errors = validate_file(path)
        if errors:
            failed = True
            for err in errors:
                print(f"ERROR {path.name}: {err}", file=sys.stderr)

    if failed:
        sys.exit(1)
    else:
        print(f"All {len(paths)} note(s) valid.")


if __name__ == "__main__":
    main()
