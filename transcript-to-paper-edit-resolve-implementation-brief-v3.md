# Transcript-to-Paper-Edit-to-Resolve Pipeline — Implementation Brief v3

## Goal

Build a practical V1 CLI that takes one spoken-word source video, transcribes it, groups the transcript into thought blocks, selects the strongest blocks using only words actually spoken in the source, proposes a coherent paper edit, and exports Resolve-friendly handoff artifacts.

Treat this as an execution brief. Make tradeoffs in favor of a working, inspectable V1.

---

## Product Outcome

### Input
- One video file
- Optional project name
- Optional editorial mode
- Optional target duration
- Optional frame rate

### Output
A project folder containing:
- raw transcript JSON and plain-text transcript
- thought blocks JSON
- scored blocks JSON
- selected edit JSON
- paper edit markdown
- cut list CSV
- project summary markdown
- optional alternates JSON and pickup suggestions markdown

### Primary user win
The user can speak freely for 10–30 minutes and get back:
- a readable transcript
- a proposed shorter sequence
- exact timestamps for every selected passage
- a rough-cut paper edit they can assemble quickly in DaVinci Resolve

---

## Non-Negotiable Rules

1. **Never invent dialogue for the main cut**
2. **Only select, trim, and reorder words actually spoken in the source**
3. **Preserve timestamp traceability at every stage**
4. **Keep all outputs inspectable by a human**
5. **Favor usefulness over theoretical elegance**

---

## V1 Scope Boundaries

### In scope
- one source video per run
- local CLI workflow
- single-speaker or otherwise simple spoken-word footage
- inspectable JSON, Markdown, and CSV outputs
- heuristic-first selection with optional LLM assistance

### Out of scope for V1
- automatic Resolve import as a launch requirement
- perfect semantic segmentation
- GUI-first workflow
- multi-camera or multi-source conform
- any rewriting of dialogue for the main cut

---

## Recommended V1 Tech Stack

- Python 3.11+
- FFmpeg
- faster-whisper
- pydantic
- pandas
- typer or argparse
- openai-compatible LLM client or pluggable local model interface
- pytest

Optional:
- OpenTimelineIO later
- FCPXML export later
- Streamlit or lightweight web UI later

---

## V1 Architecture

```text
video input
   ->
audio extraction
   ->
transcription
   ->
transcript normalization
   ->
thought block segmentation
   ->
editorial scoring
   ->
sequence selection + narrative ordering
   ->
export layer
   ->
paper edit / csv / json outputs
```

---

## Build Strategy

### Stage 1 — Transcript pipeline
Deliver:
- input validation
- audio extraction
- raw transcript JSON
- normalized transcript JSON
- plain-text transcript

Exit criterion:
`--transcript-only` produces a usable project folder.

### Stage 2 — Thought block segmentation
Deliver:
- transcript segment grouping into coherent blocks
- block ids, ranges, and labels
- stable references back to source segment ids

Exit criterion:
Every block can be traced back to original segment ids and timestamps.

### Stage 3 — Editorial intelligence
Deliver:
- heuristic scoring
- redundancy detection
- target-duration fitting inputs
- optional LLM scoring hooks

Exit criterion:
Heuristic-only mode can rank blocks without network access.

### Stage 4 — Usable edit outputs
Deliver:
- selected edit JSON
- cut list CSV
- paper edit markdown
- project summary markdown

Exit criterion:
A human can rebuild the proposed sequence manually in Resolve.

### Stage 5 — Polish
Deliver:
- alternates
- pickup suggestions
- configurable score-weight presets
- future Resolve import experiments

Exit criterion:
Polish layers do not threaten the reliability of stages 1–4.

---

## Suggested Repository Structure

```text
transcript-paper-edit/
  README.md
  pyproject.toml
  .env.example
  prompts/
    score_blocks.txt
    assign_roles.txt
    build_sequence.txt
  src/
    app/
      __init__.py
      cli.py
      config.py
      models.py
      timecode.py
      io_utils.py
      ffmpeg_utils.py
      transcribe.py
      normalize.py
      segment.py
      score.py
      select.py
      export_json.py
      export_csv.py
      export_markdown.py
      pipeline.py
      logging_utils.py
  tests/
    test_timecode.py
    test_segment.py
    test_selection.py
    test_exports.py
  examples/
    sample_config.yaml
  output/
```

---

## Module Responsibilities

### `cli.py`
Responsible for:
- parsing command-line arguments
- validating inputs
- launching pipeline
- printing output paths and summary

### `config.py`
Responsible for:
- default settings
- mode configuration
- target duration settings
- frame rate config
- model/provider config

### `io_utils.py`
Responsible for:
- creating project folders
- normalizing paths and file names
- writing JSON, Markdown, text, and CSV artifacts safely
- handling overwrite behavior cleanly

### `models.py`
Central typed data models for:
- transcript segments
- thought blocks
- scores
- selected sequence items
- project metadata

Use pydantic models for strict validation.

### `ffmpeg_utils.py`
Responsible for:
- checking FFmpeg availability
- extracting mono wav audio from source video
- returning output audio path

### `transcribe.py`
Responsible for:
- calling faster-whisper
- returning timestamped transcript segments
- attaching confidence metadata if available

### `normalize.py`
Responsible for:
- cleaning whitespace
- standardizing punctuation lightly
- preserving original wording
- filtering empty segments
- optionally merging micro-segments

### `segment.py`
Responsible for:
- grouping transcript segments into thought blocks
- deciding block boundaries
- assigning labels/topic guesses
- preserving source segment references

### `score.py`
Responsible for:
- scoring blocks
- calling heuristics and/or LLM
- computing composite score
- detecting redundancy

### `select.py`
Responsible for:
- choosing final blocks
- assigning narrative roles
- fitting target duration
- ordering the final sequence
- generating alternates

### `timecode.py`
Responsible for:
- converting seconds to timecode
- supporting frame-rate aware formatting
- handling drop/non-drop assumptions cleanly enough for V1

### `export_json.py`
Responsible for writing:
- raw transcript JSON
- thought blocks JSON
- scored blocks JSON
- selected edit JSON
- alternates JSON

### `export_csv.py`
Responsible for writing:
- cut list CSV

### `export_markdown.py`
Responsible for writing:
- paper edit markdown
- pickup suggestions markdown
- project summary markdown

### `pipeline.py`
Responsible for orchestrating:
- ingest
- transcription
- segmentation
- scoring
- selection
- export

### `logging_utils.py`
Responsible for:
- configuring console logging
- optionally creating per-run debug logs
- standardizing warning and error formatting

---

## Core Data Models

### ProjectContext
```python
class ProjectContext(BaseModel):
    project_name: str
    input_video: str
    working_dir: str
    output_dir: str
    frame_rate: float | None = None
```

### TranscriptSegment
```python
class TranscriptSegment(BaseModel):
    segment_id: str
    start: float
    end: float
    text: str
    confidence: float | None = None
```

### ThoughtBlock
```python
class ThoughtBlock(BaseModel):
    block_id: str
    segment_ids: list[str]
    start: float
    end: float
    text: str
    label: str | None = None
    topic: str | None = None
```

### BlockScores
```python
class BlockScores(BaseModel):
    clarity: float
    relevance: float
    originality: float
    emotional_force: float
    hook_potential: float
    closing_potential: float
    redundancy_penalty: float
    composite_score: float
```

### ScoredBlock
```python
class ScoredBlock(BaseModel):
    block: ThoughtBlock
    scores: BlockScores
    rationale: str | None = None
```

### SequenceItem
```python
class SequenceItem(BaseModel):
    order: int
    role: str
    block_id: str
    segment_ids: list[str]
    start: float
    end: float
    text: str
    confidence: float | None = None
```

### SelectedEdit
```python
class SelectedEdit(BaseModel):
    project_name: str
    source_video: str
    editorial_mode: str
    target_duration_seconds: int | None = None
    estimated_selected_duration_seconds: float
    sequence: list[SequenceItem]
```

---

## Command-Line UX

### Minimum command
```bash
python -m app.cli \
  --input "/path/to/video.mp4"
```

### Recommended command
```bash
python -m app.cli \
  --input "/path/to/video.mp4" \
  --project-name "rant_001" \
  --mode logical \
  --target-duration 180 \
  --frame-rate 24
```

### Suggested flags
```text
--input
--project-name
--output-dir
--mode
--target-duration
--frame-rate
--transcript-model
--llm-provider
--llm-model
--transcript-only
--heuristic-only
--no-pickups
--max-alternates
--verbose
```

---

## V1 Pipeline Pseudocode

```python
def run_pipeline(config):
    project = create_project_context(config)
    validate_runtime_dependencies(config)

    audio_path = extract_audio(project.input_video, project.working_dir)

    raw_segments = transcribe_video(
        audio_path=audio_path,
        model_name=config.transcript_model,
    )

    normalized_segments = normalize_segments(raw_segments)

    export_transcript_artifacts(
        project=project,
        raw_segments=raw_segments,
        normalized_segments=normalized_segments,
    )

    if config.transcript_only:
        return project.output_dir

    thought_blocks = build_thought_blocks(
        normalized_segments,
        mode=config.editorial_mode,
    )

    scored_blocks = score_thought_blocks(
        thought_blocks,
        mode=config.editorial_mode,
        target_duration=config.target_duration,
    )

    selected_edit, alternates, pickup_suggestions = build_selected_edit(
        scored_blocks=scored_blocks,
        mode=config.editorial_mode,
        target_duration=config.target_duration,
        max_alternates=config.max_alternates,
    )

    export_editorial_artifacts(
        project=project,
        thought_blocks=thought_blocks,
        scored_blocks=scored_blocks,
        selected_edit=selected_edit,
        alternates=alternates,
        pickup_suggestions=pickup_suggestions,
        frame_rate=config.frame_rate,
    )

    return project.output_dir
```

---

## Thought Block Segmentation Strategy

This is one of the most important parts of the system.

### V1 practical rule
Start simple:
- begin with transcript segments from faster-whisper
- merge neighboring segments into a block when:
  - time gap is below threshold
  - topic appears continuous
  - sentence feels unfinished without the next segment

### Suggested initial heuristics
- start a new block if silence gap > 1.5 seconds
- start a new block if segment begins with a clear topic shift
- start a new block if prior segment feels complete and next starts a new idea
- cap block duration, for example 15–35 seconds by default
- allow shorter blocks for punchy lines

### Future improvement
Use an LLM pass to refine rough heuristic blocks into semantically stronger thought units.

---

## Scoring Strategy

### Hybrid approach
Use a combination of:
- deterministic heuristics
- optional LLM evaluation

### Heuristic features
- shorter high-information blocks score higher
- repeated phrases reduce score
- strong declarative lines raise hook score
- emotionally vivid language raises emotional score
- direct thesis-like statements raise relevance
- obvious rambling lowers clarity

### LLM scoring pass
Feed each block with context and request:
- clarity
- relevance
- originality
- emotional force
- hook potential
- closing-line potential
- short rationale

### Important
LLM should score and label.
LLM should not rewrite block text for the main output.
When LLM output is used, request strict JSON that validates against a schema.

---

## Narrative Selection Strategy

### Default narrative roles
- hook
- setup
- expansion
- complication
- payoff
- closing

### V1 selection approach
1. choose strongest hook candidate
2. choose supporting setup
3. choose 1–3 expansion blocks
4. choose payoff/closing candidate
5. reorder for coherence
6. trim if above target duration

### Duration fitting
If selected blocks exceed target:
- first remove lower-value expansion blocks
- then swap to shorter alternates
- only then trim chosen blocks further

Do not over-fragment the final sequence in V1.
Fewer, stronger blocks are better.

---

## Editorial Modes

Support these initial modes in config:

### `raw`
- preserve texture
- tolerate pauses and rough edges
- lower penalty for disfluency

### `concise`
- prefer shorter blocks
- aggressively reduce redundancy
- favor directness

### `logical`
- prioritize thesis → development → conclusion
- emphasize argument clarity

### `punchy`
- strongly favor hooks
- favor short, high-impact lines
- allow more abrupt transitions

### `philosophical`
- preserve abstract but resonant lines
- tolerate longer contemplative development

Implement as score-weight presets.

---

## Score Weight Presets

Illustrative starting point:

```python
MODE_WEIGHTS = {
    "raw": {
        "clarity": 1.0,
        "relevance": 1.0,
        "originality": 1.0,
        "emotional_force": 1.2,
        "hook_potential": 1.0,
        "closing_potential": 1.0,
        "redundancy_penalty": 0.7,
    },
    "concise": {
        "clarity": 1.3,
        "relevance": 1.2,
        "originality": 0.9,
        "emotional_force": 1.0,
        "hook_potential": 1.1,
        "closing_potential": 1.0,
        "redundancy_penalty": 1.5,
    },
    "logical": {
        "clarity": 1.4,
        "relevance": 1.4,
        "originality": 1.0,
        "emotional_force": 0.9,
        "hook_potential": 1.0,
        "closing_potential": 1.1,
        "redundancy_penalty": 1.2,
    },
    "punchy": {
        "clarity": 1.0,
        "relevance": 1.0,
        "originality": 1.0,
        "emotional_force": 1.3,
        "hook_potential": 1.6,
        "closing_potential": 0.9,
        "redundancy_penalty": 1.1,
    },
    "philosophical": {
        "clarity": 1.0,
        "relevance": 1.1,
        "originality": 1.2,
        "emotional_force": 1.1,
        "hook_potential": 0.9,
        "closing_potential": 1.2,
        "redundancy_penalty": 0.9,
    },
}
```

---

## Export Requirements

### JSON files
Write:
- `raw_transcript.json` as the canonical transcript-segment store
- `thought_blocks.json` with block-to-segment mappings
- `scored_blocks.json` with scores and rationales
- `selected_edit.json` with the final ordered sequence
- `alternates.json` when alternates are enabled

### Markdown files
Write:
- `paper_edit.md`
- `project_summary.md`
- `pickup_suggestions.md`

`paper_edit.md` and `project_summary.md` should restate the run metadata:
- project name
- source video
- editorial mode
- target duration
- frame rate

### CSV file
Write:
- `cut_list.csv`

### Optional temp files
Keep in working directory:
- extracted wav
- raw model transcript dumps
- debug logs

---

## Example `cut_list.csv` columns

```text
order,role,block_id,segment_ids,start_seconds,end_seconds,start_tc,end_tc,duration_seconds,text
```

Use both seconds and timecode.
Seconds are easier for scripts.
Timecode is easier for editorial inspection.

---

## Resolve Handoff V1

For first working version, do not block progress on FCPXML.

The user can already work quickly if the system outputs:
- accurate timestamps
- searchable text
- ordered sequence

That means V1 success does **not** require automatic Resolve import.

The user workflow can be:
1. open transcript in Resolve
2. find proposed lines
3. assemble according to `paper_edit.md` or `cut_list.csv`
4. refine manually

---

## Resolve Handoff V2

Once V1 works:
- add internal timeline object
- convert selected edit into FCPXML
- test import into Resolve with one source clip
- validate clip order and in/out points

Do not attempt this before the JSON/CSV/Markdown flow is reliable.

---

## LLM Prompt Modules

Create prompts as versioned text files.

### `score_blocks.txt`
Task:
- evaluate blocks
- return structured JSON scores
- brief rationale
- no rewriting

### `assign_roles.txt`
Task:
- assign likely narrative role candidates to blocks

### `build_sequence.txt`
Task:
- choose best final ordered sequence under target duration
- return block ids with reasons in strict JSON
- preserve original wording

### Prompt rule
All prompts must explicitly state:
- do not invent dialogue
- do not paraphrase selected lines in final output
- use only provided transcript material

---

## Error Handling

Must handle:
- missing FFmpeg
- unreadable video file
- transcription failure
- empty transcript
- extremely short input
- LLM timeout/failure
- malformed model output
- unsupported frame rate input

### Fallback behavior
If LLM scoring or sequence-building fails:
- still generate transcript and thought block artifacts
- fall back to heuristic-only scoring and selection where possible
- write a warning into logs and the project summary
- never fail silently

---

## Logging

Log:
- input file
- extracted audio path
- transcript segment count
- thought block count
- selected block count
- total selected duration
- warnings about low confidence or weak structure

Suggested:
- normal console logs
- verbose mode
- optional debug file in project folder

---

## Testing Priorities

### Unit tests
- timecode conversion
- transcript normalization
- block segmentation
- duration calculations
- CSV export
- markdown export

### Integration tests
- end-to-end run on short sample clip
- transcript-only mode
- heuristic-only selection mode

### Golden file tests
Compare stable outputs for:
- `paper_edit.md`
- `cut_list.csv`
- `selected_edit.json`

---

## Sample Development Order

### Milestone 1
Working CLI:
- video in
- wav out
- transcript JSON/TXT out

### Milestone 2
Thought blocks:
- segment merging
- block ids
- thought block JSON

### Milestone 3
Scoring:
- heuristic composite score
- scored blocks JSON

### Milestone 4
Selection:
- simple hook/setup/closing assembly
- selected edit JSON
- paper edit markdown
- cut list CSV

### Milestone 5
LLM improvements:
- better scoring
- role assignment
- alternates
- pickup suggestions

### Milestone 6
Resolve automation:
- FCPXML proof of concept

---

## Minimal MVP Definition

The MVP is complete if it can:

1. take one spoken video
2. produce a timestamped transcript
3. group it into thought blocks
4. choose a shorter, coherent sequence using only real spoken material
5. export a cut list and paper edit the user can immediately use in Resolve

That is enough to start saving real time.

## Acceptance Checklist

A V1 build is ready to use when:
- `python -m app.cli --input ...` completes on a short spoken-word clip
- `--transcript-only` exits successfully after transcript artifacts are written
- heuristic-only mode works without an LLM
- every selected sequence item can be traced back to transcript segment ids and timestamps
- a human can assemble the suggested cut in Resolve using `paper_edit.md` and `cut_list.csv`

---

## Suggested README Sections

Codex should generate a README covering:
- what the tool does
- installation
- prerequisites
- environment variables
- CLI usage
- output files
- limitations
- future roadmap

---

## Example Environment Variables

```text
LLM_PROVIDER=openai
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=
WHISPER_MODEL=base
```

If using local models, keep provider abstraction clean.

---

## Nice V1.5 Improvements

- confidence-based warnings in transcript
- merge tiny accidental fragments
- highlight repeated themes
- emit “best single-sentence hooks” list
- export per-role alternates
- save one-line rationale per selected block

---

## Honest Engineering Guidance

Do not overbuild the first version.

Prioritize:
1. clean data model
2. reliable transcript pipeline
3. understandable exports
4. obvious manual usefulness

Do **not** get stuck on:
- GUI too early
- perfect semantic segmentation
- Resolve auto-import too early
- overcomplicated model orchestration

A rough but inspectable pipeline is much more valuable than an ambitious black box.

---

## Final Instruction to Codex

Build the first version as a practical local Python tool with a CLI.

The main objective is not cinematic perfection.
The main objective is to create a trustworthy transcript-to-paper-edit workflow that a human editor can immediately use in DaVinci Resolve.

The tool should feel like:
**a serious editorial assistant for spoken footage**

And the central rule remains:

**Use only what was actually said.**
