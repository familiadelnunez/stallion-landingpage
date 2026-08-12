# Stallion

Two businesses, one operating thesis (see `Operating_Blueprint.pdf` for the full plan):

- **Stallion Craftsmanship** — recurring home and small-property maintenance. Sells to homeowners, investors, and building/property maintenance decision-makers.
- **Stallion Media** — the internal automation studio (CRM, intake, scheduling, client portal, AI-assisted service). Sells systems work to construction company owners, but stays internal-only until Craftsmanship's field delivery is proven.

This repo is Stallion Media's build environment: the tools and automation that run both businesses.

## Architecture: WAT (Workflows, Agents, Tools)

- `workflows/` — Markdown SOPs: objective, inputs, which tools to use, expected output, edge cases.
- `tools/` — Python scripts that do the actual work (API calls, data transforms, file/DB ops).
- The agent (Claude) reads a workflow, runs the right tools in sequence, and handles failures — it doesn't try to do the work itself.

Full rules for how the agent should operate here live in `CLAUDE.md`.

## Layout

```
.tmp/                          # disposable intermediates
brand/                         # permanent reference material: brand guidelines, founding/planning docs
tools/                         # deterministic scripts
workflows/                     # SOPs
.env                           # API keys (gitignored, never commit)
credentials.json, token.json   # Google OAuth (gitignored, never commit)
requirements.txt               # Python dependencies
```

Deliverables (anything the founder needs to see or use) go to cloud services — Google Sheets, Slides, etc. Local files are for processing only.

## Setup

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Add real keys to `.env` before running any tool that needs them.
