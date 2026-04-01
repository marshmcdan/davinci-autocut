from __future__ import annotations

from app.connectors.base import BaseConnector, MockResultSeed
from app.models.result import ResultType


class WebSearchConnector(BaseConnector):
    name = "web_search"
    result_type = ResultType.WEBPAGE

    def _mock_seeds(self, query, segment):
        stem = " ".join(query.text.split()[:6]).strip()
        return [
            MockResultSeed(
                title=f"{stem.title()} essay overview",
                snippet=f"Background webpage covering {stem.lower()} and why it matters for the segment.",
                suffix="essay-overview",
            ),
            MockResultSeed(
                title=f"{stem.title()} research roundup",
                snippet="Collection of explainers, essays, and referenced material.",
                suffix="research-roundup",
            ),
        ]
