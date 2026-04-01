import json
import tempfile
import unittest
from pathlib import Path

from paperedit.models import EditorialMode, PipelineConfig, TranscriptSegment
from paperedit.pipeline import run_pipeline
from paperedit.segment import build_thought_blocks
from paperedit.timecode import seconds_to_timecode
from paperedit.transcribe import parse_plain_text_file


def sample_segments() -> list[dict[str, object]]:
    return [
        {"segment_id": "seg_0001", "start": 0.0, "end": 3.0, "text": "The point is that most people cut too early."},
        {"segment_id": "seg_0002", "start": 3.2, "end": 6.8, "text": "They grab the first strong line and skip the setup."},
        {"segment_id": "seg_0003", "start": 8.9, "end": 12.4, "text": "But the setup is what makes the payoff actually hit."},
        {"segment_id": "seg_0004", "start": 12.5, "end": 16.0, "text": "If you keep only the loudest sentence, the whole thing feels cheap."},
        {"segment_id": "seg_0005", "start": 18.5, "end": 22.0, "text": "So the real job is choosing the strongest sequence, not just the strongest quote."},
        {"segment_id": "seg_0006", "start": 22.2, "end": 25.7, "text": "That is why a paper edit matters before you touch the timeline."},
    ]


class PaperEditTests(unittest.TestCase):
    def test_seconds_to_timecode_formats_non_drop(self) -> None:
        self.assertEqual(seconds_to_timecode(12.5, 24.0), "00:00:12:12")

    def test_build_thought_blocks_splits_on_large_gap(self) -> None:
        segments = [
            TranscriptSegment("seg_1", 0.0, 2.0, "This is one idea."),
            TranscriptSegment("seg_2", 2.1, 4.0, "It keeps going."),
            TranscriptSegment("seg_3", 6.5, 8.0, "Now we changed topics."),
        ]
        blocks = build_thought_blocks(segments, gap_threshold=1.5, max_block_seconds=30.0, min_block_seconds=1.0)
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0].segment_ids, ["seg_1", "seg_2"])
        self.assertEqual(blocks[1].segment_ids, ["seg_3"])

    def test_plain_text_parser_creates_synthetic_segments(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "notes.txt"
            path.write_text("First idea\n\nSecond idea with more words\n", encoding="utf-8")
            segments = parse_plain_text_file(path)
            self.assertEqual(len(segments), 2)
            self.assertLess(segments[0].start, segments[0].end)
            self.assertLess(segments[0].end, segments[1].start)

    def test_pipeline_from_json_writes_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            input_path = tmp_path / "segments.json"
            input_path.write_text(json.dumps(sample_segments()), encoding="utf-8")
            config = PipelineConfig(
                input_path=str(input_path),
                output_dir=str(tmp_path / "out"),
                project_name="logic-demo",
                mode=EditorialMode.LOGICAL,
                target_duration=18,
                max_alternates=2,
            )
            result = run_pipeline(config)
            output_dir = Path(result.context.output_dir)
            self.assertTrue((output_dir / "raw_transcript.json").exists())
            self.assertTrue((output_dir / "thought_blocks.json").exists())
            self.assertTrue((output_dir / "selected_edit.json").exists())
            self.assertTrue((output_dir / "cut_list.csv").exists())
            self.assertGreaterEqual(len(result.thought_blocks), 2)
            self.assertTrue(result.selected_edit is not None)
            self.assertGreaterEqual(len(result.selected_edit.sequence), 2)
            self.assertTrue(any(item.segment_ids for item in result.selected_edit.sequence))
