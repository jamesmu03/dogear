#!/usr/bin/env bash

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate

pip install python-frontmatter anthropic requests python-dotenv pypdf python-docx

if [ ! -f ".env" ]; then
  echo "ANTHROPIC_API_KEY=your-api-key-here" > .env
  echo ".env created — open it and replace 'your-api-key-here' with your Anthropic API key."
else
  echo ".env already exists, skipping."
fi

echo "Setup complete. See WORKFLOW.md to add your first paper."
