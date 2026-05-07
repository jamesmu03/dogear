# dogear

<img src="logo.png" width="120" />

A personal academic paper notes system for PhD students. Track papers you've read, write structured notes, and layer in AI-generated summaries — so you can return to any paper and reconstruct the key ideas without rereading.

**This is a GitHub Template Repository.** Click "Use this template" on GitHub to create your own private copy with no fork link.

---

## What it is

Each paper gets one markdown file with two halves: your human notes and an AI summary. The AI summary is generated after you've written your own notes — never before. The enforced ordering is intentional: the AI is a memory aid and retrieval tool, not a reading shortcut.

See [`examples/vaswani-2017-attention.md`](examples/vaswani-2017-attention.md) for a complete filled-in note (Vaswani et al. 2017, "Attention Is All You Need").

---

## Directory structure

```
papers/
  notes/       ← one .md file per paper
  index.md     ← auto-generated reading log
scripts/
  ai_read.py        ← generates AI summary for a note
  generate_index.py ← rebuilds index.md from frontmatter
  setup.sh          ← one-command setup
templates/
  paper.md     ← blank note template
examples/
  vaswani-2017-attention.md
```

---

## Setup

```bash
bash scripts/setup.sh
```

Then open `.env` and replace `your-api-key-here` with your [Anthropic API key](https://console.anthropic.com/).

---

## Filename convention

`lastname-year-slug.md` — e.g. `vaswani-2017-attention.md`

---

## Usage

See [WORKFLOW.md](WORKFLOW.md) for the full step-by-step guide.

---

## Credits

The approach to reading papers in this repo was shaped by the guidance of [Ceci Schmitz](https://www.linkedin.com/in/ceci-schmitz/), from whom I learned a great deal during my time at the Viventi Lab at Duke.

Logo generated with Gemini.
