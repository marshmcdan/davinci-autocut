from __future__ import annotations

from app.connectors import (
    InternetArchiveConnector,
    NewsSearchConnector,
    PexelsConnector,
    UnsplashConnector,
    WebSearchConnector,
    WikimediaConnector,
)
from app.connectors.base import BaseConnector


def build_connector_registry() -> dict[str, BaseConnector]:
    connectors: list[BaseConnector] = [
        WebSearchConnector(),
        NewsSearchConnector(),
        UnsplashConnector(),
        PexelsConnector(),
        WikimediaConnector(),
        InternetArchiveConnector(),
    ]
    return {connector.name: connector for connector in connectors}
