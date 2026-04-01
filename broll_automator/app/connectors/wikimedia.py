from __future__ import annotations

from app.connectors.base import BaseConnector, MockResultSeed
from app.models.result import ResultType


class WikimediaConnector(BaseConnector):
    name = "wikimedia"
    result_type = ResultType.IMAGE

    def _mock_seeds(self, query, segment):
        topic = (segment.abstract_topics or segment.entities.get("organizations") or ["historical topic"])[0]
        return [
            MockResultSeed(
                title=f"{topic.title()} archival image",
                snippet="Reference image with documentary feel and provenance-friendly framing.",
                suffix="archive-image",
            ),
            MockResultSeed(
                title=f"{topic.title()} public domain visual",
                snippet="Public-domain style illustration or historical image stand-in.",
                suffix="public-domain",
            ),
        ]
