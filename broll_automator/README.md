# B-Roll Automator

B-Roll Automator is a standalone Python CLI prototype for turning a script into a structured research-and-assets package for YouTube video production.

The first phase is intentionally practical:

- ingest a script from file or raw text
- segment it into `SEG01`, `SEG02`, and so on
- extract basic entities and visual motifs
- generate multiple search queries per segment
- run mock connectors for web, news, image, and archive sources
- rank and dedupe normalized results
- export JSON, CSV, and Markdown deliverables

## Status

This version is designed to be runnable in `--mock` mode with no API keys.

Live connectors are left as clear TODO points so the repo stays useful before any production integrations are wired in.

## Install

```bash
cd broll_automator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python -m app.main run-text \
  --title "Attention Machine" \
  --text "Platforms reward outrage because outrage is measurable. People are starving for silence, place, and ritual." \
  --mock
```

You can also run from a file:

```bash
python -m app.main run \
  --input ./sample.md \
  --title "Attention Machine" \
  --mock
```

## Output

Each run creates a timestamped project folder inside `projects/` with:

- `segments.json`
- `queries.json`
- `raw_results.json`
- `article_links.csv`
- `video_links.csv`
- `image_links.csv`
- `asset_manifest.csv`
- `link_list.md`
- `shot_suggestions.md`
- `edit_notes.md`
- `run_summary.json`

## Commands

- `run`
- `run-text`
- `exports`
- `resume`

## Notes

- `--mock` is the intended first-run path.
- Connectors are normalized behind one schema so real integrations can be added later without changing exports.
- This app is intentionally separate from the DaVinci Resolve tooling in the parent workspace.
