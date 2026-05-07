#!/usr/bin/env python3
"""Generate AI summary for a paper note. Run after completing your human notes."""

import sys
import json
import re
import argparse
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


def extract_pdf_text(path: Path) -> str:
    try:
        import pypdf
        reader = pypdf.PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    except ImportError:
        print("ERROR: pypdf not installed. Run: pip install pypdf")
        sys.exit(1)


def extract_docx_text(path: Path) -> str:
    try:
        import docx
        doc = docx.Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except ImportError:
        print("ERROR: python-docx not installed. Run: pip install python-docx")
        sys.exit(1)


def extract_file_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf_text(path)
    elif suffix in {".docx", ".doc"}:
        return extract_docx_text(path)
    else:
        print(f"ERROR: unsupported file type '{suffix}' — use .pdf or .docx")
        sys.exit(1)


def human_notes_empty(content: str) -> bool:
    human_block_match = re.search(
        r"## Human notes\s*(.*?)\s*---\s*## AI summary",
        content,
        re.DOTALL,
    )
    if not human_block_match:
        return True
    block = human_block_match.group(1)
    stripped = re.sub(r"###.*", "", block)
    stripped = re.sub(r"<!--.*?-->", "", stripped, flags=re.DOTALL)
    return stripped.strip() == ""


def build_prompt(meta: dict, human_notes: str, paper_text: str | None) -> str:
    parts = [
        f"Title: {meta.get('title', 'Unknown')}",
        f"Authors: {meta.get('authors', 'Unknown')}",
        f"Year: {meta.get('year', 'Unknown')}",
    ]
    if paper_text:
        # Cap at ~12k chars to stay within reasonable token limits
        truncated = paper_text[:12000]
        if len(paper_text) > 12000:
            truncated += "\n[truncated]"
        parts.append(f"Paper text:\n{truncated}")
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
        "present in the paper but absent from the student's notes, as a plain string. "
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
    pattern = rf"(## AI summary.*?{re.escape(header)}\n)(.*?)(\n###|\n---)"
    replacement = rf"\g<1>{value}\n\g<3>"
    return re.sub(pattern, replacement, content, count=1, flags=re.DOTALL)


def main():
    parser = argparse.ArgumentParser(description="Generate AI summary for a paper note.")
    parser.add_argument("note", help="Path to the .md note file")
    parser.add_argument("--file", help="Path to the paper PDF or DOCX for richer context")
    args = parser.parse_args()

    note_path = args.note

    errors = validate_file(Path(note_path))
    if errors:
        for err in errors:
            print(f"ERROR: {err}")
        sys.exit(1)

    with open(note_path, "r") as f:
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

    if args.file:
        print(f"Extracting text from {args.file}...")
        paper_text = extract_file_text(Path(args.file))
        print(f"Extracted {len(paper_text)} characters.")
    else:
        paper_text = fetch_abstract(post.get("doi", ""))
        if paper_text:
            print("Using abstract from Unpaywall.")
        else:
            print("No DOI or abstract found — proceeding with human notes only.")

    prompt = build_prompt(dict(post), post.content, paper_text)

    client = anthropic.Anthropic()
    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_json = message.content[0].text.strip()
    raw_json = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_json, flags=re.DOTALL)

    try:
        result = json.loads(raw_json)
    except json.JSONDecodeError as e:
        print(f"Failed to parse AI response as JSON: {e}")
        print("Raw response:", raw_json[:500])
        sys.exit(1)

    body = post.content
    for field, value in result.items():
        if isinstance(value, list):
            value = "\n".join(f"- {item}" for item in value)
        body = write_ai_section(body, field, value)

    post["ai_read"] = True
    post.content = body
    updated = frontmatter.dumps(post)

    with open(note_path, "w") as f:
        f.write(updated)

    print(f"AI summary written to {note_path}")


if __name__ == "__main__":
    main()
