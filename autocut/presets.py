from __future__ import annotations

import json
from pathlib import Path

from autocut.models import ActionMode, OrderMode, Settings


def builtin_presets() -> dict[str, Settings]:
    return {
        "Narrative 15s": Settings(
            target_seconds=15.0,
            intro_seconds=1.5,
            intro_slices=8,
            ramp_start_seconds=0.9,
            ramp_end_seconds=0.2,
            final_seconds=1.25,
            max_slices_per_clip=1,
        ),
        "Narrative 30s": Settings(
            target_seconds=30.0,
            intro_seconds=3.0,
            intro_slices=12,
            ramp_start_seconds=1.2,
            ramp_end_seconds=0.25,
            final_seconds=2.5,
            max_slices_per_clip=1,
        ),
        "Fixed 1s Recut": Settings(
            action_mode=ActionMode.FIXED_LENGTH,
            section_seconds=12.0,
            fixed_slice_seconds=1.0,
            order_mode=OrderMode.SHUFFLE,
        ),
        "Shuffle Assembly": Settings(
            action_mode=ActionMode.SHUFFLE_ASSEMBLY,
            section_seconds=18.0,
            order_mode=OrderMode.SHUFFLE,
        ),
    }


class PresetStore:
    def __init__(self, path: Path):
        self.path = path

    def _load_custom(self) -> dict[str, Settings]:
        if not self.path.exists():
            return {}
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        return {name: Settings.from_dict(data) for name, data in payload.items()}

    def _save_custom(self, presets: dict[str, Settings]) -> None:
        payload = {name: settings.to_dict() for name, settings in presets.items()}
        self.path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")

    def all(self) -> dict[str, Settings]:
        merged = builtin_presets()
        merged.update(self._load_custom())
        return merged

    def get(self, name: str) -> Settings | None:
        return self.all().get(name)

    def save(self, name: str, settings: Settings) -> None:
        custom = self._load_custom()
        custom[name] = settings.normalized()
        self._save_custom(custom)

    def delete(self, name: str) -> None:
        custom = self._load_custom()
        if name not in custom:
            raise KeyError("Built-in presets cannot be deleted.")
        del custom[name]
        self._save_custom(custom)

    def is_builtin(self, name: str) -> bool:
        return name in builtin_presets()
