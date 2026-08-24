"""Source ingestion framework for official government job notifications."""

from app.ingestion.base import DiscoveredNotification, DiscoveryBatch
from app.ingestion.config import SourceConfig, load_source_config, load_source_configs

__all__ = [
    "DiscoveredNotification",
    "DiscoveryBatch",
    "SourceConfig",
    "load_source_config",
    "load_source_configs",
]
