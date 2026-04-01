import unittest

from autocut.engine import build_linear_ramp_durations, frames_from_seconds, make_plan
from autocut.models import ActionMode, OrderMode, Settings, SourceClip


def make_source_clips(count: int, clip_frames: int = 300) -> list[SourceClip]:
    clips = []
    for idx in range(count):
        clips.append(
            SourceClip(
                source_id=f"clip-{idx}",
                name=f"DJI_20240101120000_{idx:04d}.MP4",
                media_pool_item=object(),
                source_start_frame=0,
                source_end_frame=clip_frames,
                sort_key=((20240101120000, idx), idx),
                origin="test",
            )
        )
    return clips


class EngineTests(unittest.TestCase):
    def test_linear_ramp_matches_exact_total(self) -> None:
        durations = build_linear_ramp_durations(total_frames=247, start_frames=32, end_frames=6)
        self.assertTrue(durations)
        self.assertEqual(sum(durations), 247)

    def test_narrative_plan_hits_exact_target(self) -> None:
        fps = 24.0
        settings = Settings(
            target_seconds=18.0,
            intro_seconds=2.0,
            intro_slices=6,
            ramp_start_seconds=0.8,
            ramp_end_seconds=0.2,
            final_seconds=1.0,
            max_slices_per_clip=1,
            min_skip_seconds=0.0,
            max_skip_seconds=0.0,
            min_jump_seconds=0.0,
            max_jump_seconds=0.0,
        )
        plan = make_plan(settings, make_source_clips(40, 400), fps)
        self.assertFalse(plan.errors)
        self.assertEqual(plan.used_frames, frames_from_seconds(18.0, fps))

    def test_fixed_length_plan_uses_requested_section(self) -> None:
        fps = 25.0
        settings = Settings(
            action_mode=ActionMode.FIXED_LENGTH,
            order_mode=OrderMode.SHUFFLE,
            section_seconds=5.0,
            fixed_slice_seconds=1.0,
        )
        plan = make_plan(settings, make_source_clips(10, 100), fps)
        self.assertFalse(plan.errors)
        self.assertEqual(len(plan.slices), 5)
        self.assertEqual(plan.used_frames, frames_from_seconds(5.0, fps))

    def test_shuffle_assembly_trims_last_clip_to_fit(self) -> None:
        fps = 25.0
        settings = Settings(
            action_mode=ActionMode.SHUFFLE_ASSEMBLY,
            section_seconds=7.0,
        )
        plan = make_plan(settings, make_source_clips(3, 100), fps)
        self.assertFalse(plan.errors)
        self.assertEqual(plan.used_frames, frames_from_seconds(7.0, fps))


if __name__ == "__main__":
    unittest.main()
