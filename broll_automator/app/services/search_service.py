from __future__ import annotations

from app.connectors.base import BaseConnector
from app.models.query import SearchQuery
from app.models.result import SearchResult
from app.models.segment import Segment
from app.services.logging_service import RunLogger


def run_searches(
    *,
    queries: list[SearchQuery],
    segments: list[Segment],
    registry: dict[str, BaseConnector],
    mock: bool,
    logger: RunLogger,
) -> tuple[list[SearchResult], list[str]]:
    warnings: list[str] = []
    by_segment = {segment.segment_id: segment for segment in segments}
    results: list[SearchResult] = []

    for query in queries:
        segment = by_segment[query.segment_id]
        targets = query.source_targets or list(registry.keys())
        for target in targets:
            connector = registry.get(target)
            if connector is None:
                warning = f"Unknown connector '{target}' for {query.query_id}"
                logger.warning(warning)
                warnings.append(warning)
                continue
            try:
                results.extend(connector.search(query, segment, mock=mock))
            except NotImplementedError as exc:
                warning = str(exc)
                logger.warning(warning)
                warnings.append(warning)
            except Exception as exc:
                warning = f"{connector.name} failed for {query.query_id}: {exc}"
                logger.error(warning)
                warnings.append(warning)

    return results, warnings
