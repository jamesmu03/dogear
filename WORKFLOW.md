# Workflow

## Adding a paper

1. Copy the template:
   ```bash
   cp templates/paper.md papers/notes/lastname-year-slug.md
   ```
2. Fill in the frontmatter fields (title, authors, year, status, doi if available).
3. Read the paper.
4. Write your human notes — Summary, Key claims, Methods, Connections, Questions.
5. Commit:
   ```bash
   git add papers/notes/lastname-year-slug.md
   git commit -m "read: lastname-year-slug"
   ```
6. Run the AI step:
   ```bash
   python scripts/ai_read.py papers/notes/lastname-year-slug.md
   ```
   For a richer summary (recommended for papers in review or where the abstract is thin), pass the PDF or DOCX:
   ```bash
   python scripts/ai_read.py papers/notes/lastname-year-slug.md --file /path/to/paper.pdf
   ```
   This will refuse to run if your human notes are empty. That's intentional — the AI reads second, always.
7. Read the AI summary. Write your Delta section (your freeform reflection on what it caught, missed, or got wrong).
8. Commit:
   ```bash
   git add papers/notes/lastname-year-slug.md
   git commit -m "ai: lastname-year-slug"
   ```
9. Update the index:
   ```bash
   python scripts/generate_index.py
   git add papers/index.md
   git commit -m "index: update"
   ```

## API costs

`ai_read.py` calls the Anthropic API each time it runs, which incurs a small cost per paper. Check current pricing at https://anthropic.com/pricing. Running it selectively on papers you've fully read and plan to return to is more economical than running it on everything.

## Querying your notes

Because notes are plain markdown with YAML frontmatter, you can use standard tools:

```bash
# Find all papers tagged "attention"
grep -rl "attention" papers/notes/

# List all papers with status: read
grep -rl "status: read" papers/notes/

# Search across all notes for a term
grep -r "transformer" papers/notes/
```

GitHub's search also indexes your notes if the repo is private, letting you search across all fields from the web UI.
