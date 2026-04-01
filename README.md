# DaVinci AutoCut

DaVinci AutoCut is a local Python desktop tool for building fast assembly edits inside DaVinci Resolve with more predictable timing than the original one-off script.

## What v1 does

- Builds exact-length narrative cuts with an intro, pacing ramp, and final hold.
- Pulls source material from either a timeline video track or a Media Pool bin.
- Lets you preview a cut plan before applying it.
- Includes app-level `Undo` and `Redo` for the AutoCut output tracks.
- Writes generated edits onto dedicated `AutoCut V1` output tracks in the current timeline.
- Includes utility actions for shuffled clip assemblies and fixed-length recuts.
- Saves and loads named presets from `presets.json`.

## Run

1. Open DaVinci Resolve and load the project and timeline you want to work in.
2. From this folder, run:

```bash
python3 app.py
```

## Paper Edit Prototype

This repo now also contains a separate transcript-to-paper-edit prototype under `paperedit/`.

Run it with:

```bash
python3 -m paperedit --input /path/to/transcript.json
```

Or:

```bash
python3 paperedit_app.py --input /path/to/transcript.json
```

Notes:
- JSON, SRT, VTT, TXT, and Markdown transcript inputs work today.
- Video input is wired up, but it requires local `ffmpeg` and `faster_whisper` to be installed.
- Outputs are written into `./paperedit-output/` by default.

## Notes

- The Resolve Python module is bootstrapped from the standard Blackmagic scripting path on macOS and Windows.
- Linked-audio placement uses Resolve's clip append behavior. The app first tries to target a dedicated audio output track and falls back to Resolve's default routing if the host version ignores explicit audio track hints.
- Source clips are never deleted. The app clears and rebuilds only its named output tracks.
- Ingest-time auto-titling now lives as a separate sibling tool at `../video-retitler` so folder-level rename workflows stay decoupled from Resolve timeline editing.
