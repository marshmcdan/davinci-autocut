from __future__ import annotations

from dataclasses import dataclass

from app.models.query import SearchQuery
from app.models.result import ResultType, SearchResult
from app.models.segment import Segment
from app.utils.slug import slugify


@dataclass(slots=True)
class MockResultSeed:
    title: str
    snippet: str
    suffix: str


class BaseConnector:
    name = "base"
    result_type = ResultType.WEBPAGE

    def search(self, query: SearchQuery, segment: Segment, mock: bool) -> list[SearchResult]:
        if mock:
            return self._mock_results(query, segment)
        return self._live_results(query, segment)

    def _live_results(self, query: SearchQuery, segment: Segment) -> list[SearchResult]:
        # TODO: Replace with real API integration while keeping mock mode intact.
        raise NotImplementedError(f"{self.name} live integration is not implemented yet.")

    def _mock_results(self, query: SearchQuery, segment: Segment) -> list[SearchResult]:
        seeds = self._mock_seeds(query, segment)
        results: list[SearchResult] = []
        base_slug = slugify(query.text)[:60] or "query"
        for index, seed in enumerate(seeds, start=1):
            results.append(
                SearchResult(
                    result_id=f"{query.query_id}_{self.name}_{index}",
                    segment_id=query.segment_id,
                    query_id=query.query_id,
                    query_type=query.query_type,
                    source_name=self.name,
                    result_type=self.result_type,
                    title=seed.title,
                    url=f"https://example.com/{self.name}/{base_slug}/{seed.suffix}",
                    snippet=seed.snippet,
                    creator=f"{self.name.title()} Mock",
                    license="Mock Use Only",
                    score=0.0,
                    raw_payload={"mock": True, "connector": self.name},
                )
            )
        return results

    def _mock_seeds(self, query: SearchQuery, segment: Segment) -> list[MockResultSeed]:
        fragment = " ".join(query.text.split()[:5]).strip()
        return [
            MockResultSeed(
                title=f"{fragment.title()} reference",
                snippet=f"Mock {self.name} result based on {segment.segment_id}: {segment.text[:90]}",
                suffix="reference-1",
            ),
            MockResultSeed(
                title=f"{fragment.title()} visual example",
                snippet=f"Visual support for {query.query_type.value} queries and segment motifs.",
                suffix="reference-2",
            ),
        ]
