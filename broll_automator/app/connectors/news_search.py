from __future__ import annotations

from app.connectors.base import BaseConnector, MockResultSeed
from app.models.result import ResultType


class NewsSearchConnector(BaseConnector):
    name = "news_search"
    result_type = ResultType.ARTICLE

    def _mock_seeds(self, query, segment):
        stem = " ".join(query.text.split()[:6]).strip()
        return [
            MockResultSeed(
                title=f"{stem.title()} in the headlines",
                snippet="Reported article angle tied to current events and public discussion.",
                suffix="headlines",
            ),
            MockResultSeed(
                title=f"Why {stem.lower()} keeps escalating",
                snippet=f"Feature-style article inspired by {segment.segment_id}.",
                suffix="feature",
            ),
        ]
