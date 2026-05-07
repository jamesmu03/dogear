#!/usr/bin/env python3
"""Generate AI summary for a paper note. Run after completing your human notes."""

import sys
import json
import re
from pathlib import Path
import requests
import frontmatter
import anthropic
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent))
from validate import validate_file

load_dotenv()

UNPAYWALL_EMAIL = "test@example.com"  # replace with your email for attribution


def fetch_abstract(doi: str) -> str | None:
    if not doi:
        return None
    try:
        resp = requests.get(
            f"https://api.unpaywall.org/v2/{doi}?email={UNPAYWALL_EMAIL}",
            timeout=10,
        )
        if resp.ok:
            data = resp.json()
            return data.get("abstract") or data.get("z_authors_str")
    except Exception:
        pass
    return None


def human_notes_empty(content: str) -> bool:
    human_block_match = re.search(
        r"## Human notes\s*(.*?)\s*---\s*## AI summary",
        content,
        re.DOTALL,
    )
    if not human_block_match:
        return True
    block = human_block_match.group(1)
    # Strip section headers and HTML comments
    stripped = re.sub(r"###.*", "", block)
    stripped = re.sub(r"<!--.*?-->", "", stripped, flags=re.DOTALL)
    return stripped.strip() == ""


def build_prompt(meta: dict, human_notes: str, abstract: str | None) -> str:
    parts = [
        f"Title: {meta.get('title', 'Unknown')}",
        f"Authors: {meta.get('authors', 'Unknown')}",
        f"Year: {meta.get('year', 'Unknown')}",
    ]
    if abstract:
        parts.append(f"Abstract:\n{abstract}")
    parts.append(f"\nStudent's human notes:\n{human_notes}")
    parts.append(
        "\nWrite a structured AI summary of this paper. Be terse and specific — "
        "no padding, no hedging phrases like 'the authors argue that'. "
        "All values must be strings (no arrays). "
        "Return a JSON object with exactly these keys:\n"
        "- summary: 1-2 paragraph summary as a plain string\n"
        "- key_claims: markdown bullet list (- item) as a single string\n"
        "- methods: how the work was done (experimental setup, datasets, theory) as a plain string\n"
        "- connections: connections to related literature as a plain string\n"
        "- delta: specific claims, caveats, methodological details, or limitations "
        "present in the paper/abstract but absent from the student's notes, as a plain string. "
        "If the notes are comprehensive, say so in one sentence.\n\n"
        "Return only the JSON object, no surrounding text."
    )
    return "\n".join(parts)


def write_ai_section(content: str, field: str, value: str) -> str:
    section_map = {
        "summary": "### Summary",
        "key_claims": "### Key claims",
        "methods": "### Methods",
        "connections": "### Connections",
        "delta": "### What the AI flagged that you missed",
    }
    header = section_map[field]
    # Find the header inside the AI summary block and replace content until next ### or ---
    pattern = rf"(## AI summary.*?{re.escape(header)}\n)(.*?)(\n###|\n---)"
    replacement = rf"\g<1>{value}\n\g<3>"
    return re.sub(pattern, replacement, content, count=1, flags=re.DOTALL)


def main():
    if len(sys.argv) != 2:
        print("Usage: python ai_read.py papers/notes/<filename>.md")
        sys.exit(1)

    path = sys.argv[1]

    errors = validate_file(Path(path))
    if errors:
        for err in errors:
            print(f"ERROR: {err}")
        sys.exit(1)

    with open(path, "r") as f:
        raw = f.read()

    post = frontmatter.loads(raw)

    if post.get("ai_read") is True:
        print(
            "AI summary already exists. "
            "Delete the AI summary section and set ai_read: false to regenerate."
        )
        sys.exit(1)

    if human_notes_empty(post.content):
        print(
            "Human notes must be completed before running ai_read. "
            "Write your notes first."
        )
        sys.exit(1)

    abstract = fetch_abstract(post.get("doi", ""))

    prompt = build_prompt(dict(post), post.content, abstract)

    client = anthropic.Anthropic()
    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_json = message.content[0].text.strip()
    # Strip markdown code fences if present
    raw_json = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_json, flags=re.DOTALL)

    try:
        result = json.loads(raw_json)
    except json.JSONDecodeError as e:
        print(f"Failed to parse AI response as JSON: {e}")
        print("Raw response:", raw_json[:500])
        sys.exit(1)

    content = raw

    # Strip YAML front matter to get the body, then reconstruct
    body = post.content
    for field, value in result.items():
        if isinstance(value, list):
            value = "\n".join(f"- {item}" for item in value)
        body = write_ai_section(body, field, value)

    # Rebuild the file with updated frontmatter
    post["ai_read"] = True
    post.content = body
    updated = frontmatter.dumps(post)

    with open(path, "w") as f:
        f.write(updated)

    print(f"AI summary written to {path}")


if __name__ == "__main__":
    main()
