from __future__ import annotations

from pathlib import Path

from app.utils.files import ensure_dir
from app.utils.time import utc_now_iso


class RunLogger:
    def __init__(self, project_dir: Path) -> None:
        logs_dir = ensure_dir(project_dir / "logs")
        self.run_log = logs_dir / "run.log"
        self.errors_log = logs_dir / "errors.log"

    def info(self, message: str) -> None:
        self._append(self.run_log, "INFO", message)

    def warning(self, message: str) -> None:
        self._append(self.run_log, "WARN", message)

    def error(self, message: str) -> None:
        self._append(self.run_log, "ERROR", message)
        self._append(self.errors_log, "ERROR", message)

    def _append(self, path: Path, level: str, message: str) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(f"{utc_now_iso()} [{level}] {message}\n")
