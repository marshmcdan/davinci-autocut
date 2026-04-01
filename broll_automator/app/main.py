from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from app.config import AppConfig
from app.models.project import ProjectRecord
from app.models.query import SearchQuery
from app.models.result import SearchResult
from app.models.segment import Segment
from app.pipelines.run_pipeline import rerun_existing_project, run_broll_pipeline
from app.services.export_service import export_existing_project
from app.utils.files import read_json

cli = typer.Typer(help="B-Roll Automator CLI")


def _base_dir() -> Path:
    return Path(__file__).resolve().parent.parent


def _config() -> AppConfig:
    return AppConfig.from_env()


@cli.command("run")
def run(
    input: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    title: str = typer.Option(...),
    mode: str = typer.Option(_config().default_mode),
    style: str = typer.Option(_config().default_style),
    aggressiveness: str = typer.Option(_config().default_aggressiveness),
    mock: bool = typer.Option(_config().mock_default, help="Use mock connectors and placeholder assets."),
) -> None:
    text = input.read_text(encoding="utf-8")
    summary = run_broll_pipeline(
        title=title,
        text=text,
        input_path=input,
        base_dir=_base_dir(),
        config=_config(),
        mode=mode,
        style=style,
        aggressiveness=aggressiveness,
        mock=mock,
    )
    typer.echo(json.dumps(summary.model_dump(), indent=2))


@cli.command("run-text")
def run_text(
    title: str = typer.Option(...),
    text: str = typer.Option(...),
    mode: str = typer.Option(_config().default_mode),
    style: str = typer.Option(_config().default_style),
    aggressiveness: str = typer.Option(_config().default_aggressiveness),
    mock: bool = typer.Option(_config().mock_default, help="Use mock connectors and placeholder assets."),
) -> None:
    summary = run_broll_pipeline(
        title=title,
        text=text,
        input_path=None,
        base_dir=_base_dir(),
        config=_config(),
        mode=mode,
        style=style,
        aggressiveness=aggressiveness,
        mock=mock,
    )
    typer.echo(json.dumps(summary.model_dump(), indent=2))


@cli.command("exports")
def exports(
    project: Path = typer.Option(..., exists=True, file_okay=False, readable=True),
) -> None:
    outputs = export_existing_project(project)
    typer.echo(json.dumps(outputs, indent=2))


@cli.command("resume")
def resume(
    project: Path = typer.Option(..., exists=True, file_okay=False, readable=True),
    mock: Optional[bool] = typer.Option(None, help="Override stored mock mode."),
) -> None:
    summary = rerun_existing_project(project, base_dir=_base_dir(), config=_config(), mock_override=mock)
    typer.echo(json.dumps(summary.model_dump(), indent=2))


if __name__ == "__main__":
    cli()
