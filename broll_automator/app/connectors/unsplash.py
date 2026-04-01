from __future__ import annotations

from app.connectors.base import BaseConnector, MockResultSeed
from app.models.result import ResultType


class UnsplashConnector(BaseConnector):
    name = "unsplash"
    result_type = ResultType.IMAGE

    def _mock_seeds(self, query, segment):
        motif = segment.visual_motifs[0] if segment.visual_motifs else "editorial scene"
        return [
            MockResultSeed(
                title=f"{motif.title()} photograph",
                snippet="Still image reference with clean editorial composition.",
                suffix="photo-1",
            ),
            MockResultSeed(
                title=f"{motif.title()} in natural light",
                snippet="Alternate still option with calmer mood and wider framing.",
                suffix="photo-2",
            ),
        ]
