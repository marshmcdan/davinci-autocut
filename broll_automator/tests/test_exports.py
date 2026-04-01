from pathlib import Path

from app.config import AppConfig
from app.pipelines.run_pipeline import run_broll_pipeline


def test_pipeline_writes_expected_outputs(tmp_path: Path) -> None:
    config = AppConfig(projects_dir=tmp_path / "projects")
    summary = run_broll_pipeline(
        title="Attention Machine",
        text="Platforms reward outrage because outrage is measurable.\n\nPeople are starving for silence, place, and ritual.",
        input_path=None,
        base_dir=tmp_path,
        config=config,
        mode="youtube",
        style="balanced",
        aggressiveness="medium",
        mock=True,
    )

    project_dir = Path(summary.project.project_dir)
    assert project_dir.exists()
    for filename in (
        "segments.json",
        "queries.json",
        "raw_results.json",
        "article_links.csv",
        "video_links.csv",
        "image_links.csv",
        "asset_manifest.csv",
        "link_list.md",
        "shot_suggestions.md",
        "edit_notes.md",
        "run_summary.json",
    ):
        assert (project_dir / filename).exists(), filename
