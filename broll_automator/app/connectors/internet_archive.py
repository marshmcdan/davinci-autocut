from __future__ import annotations

from app.connectors.base import BaseConnector, MockResultSeed
from app.models.result import ResultType


class InternetArchiveConnector(BaseConnector):
    name = "internet_archive"
    result_type = ResultType.ARCHIVE

    def _mock_seeds(self, query, segment):
        topic = " ".join(query.text.split()[:5]).strip()
        return [
            MockResultSeed(
                title=f"{topic.title()} archive collection",
                snippet="Archival collection that may contain long-tail reference material.",
                suffix="collection",
            ),
            MockResultSeed(
                title=f"{topic.title()} historical footage",
                snippet="Archive entry that could inspire documentary texture or cited references.",
                suffix="historical-footage",
            ),
        ]
