from __future__ import annotations

from app.connectors.base import BaseConnector, MockResultSeed
from app.models.result import ResultType


class PexelsConnector(BaseConnector):
    name = "pexels"
    result_type = ResultType.VIDEO

    def _mock_seeds(self, query, segment):
        motif = segment.visual_motifs[0] if segment.visual_motifs else "cinematic scene"
        return [
            MockResultSeed(
                title=f"{motif.title()} stock clip",
                snippet="Short b-roll clip suitable for pacing, texture, and scene transitions.",
                suffix="clip-1",
            ),
            MockResultSeed(
                title=f"{motif.title()} slow motion sequence",
                snippet="Alternative clip with a more reflective pace.",
                suffix="clip-2",
            ),
        ]
