from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, HttpUrl


class LegalReview(BaseModel):
    status: Literal["pending", "approved", "blocked"] = "pending"
    robots_url: HttpUrl | None = None
    reviewed_at: str | None = None
    notes: str | None = None


class ScrapeSettings(BaseModel):
    listing_url: HttpUrl | None = None
    request_delay_seconds: float = 2.0
    max_concurrency: int = 1
    listing_selector: str | None = None
    item_selector: str | None = None
    pdf_link_selector: str | None = None
    pagination_selector: str | None = None


class SourceConfig(BaseModel):
    key: str
    name: str
    scope: Literal["central", "state"]
    state: str | None = None
    base_url: HttpUrl
    enabled: bool = False
    legal_review: LegalReview = Field(default_factory=LegalReview)
    scrape: ScrapeSettings = Field(default_factory=ScrapeSettings)


def load_source_configs(config_dir: Path) -> list[SourceConfig]:
    configs: list[SourceConfig] = []
    for path in sorted(config_dir.glob("*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        configs.append(SourceConfig.model_validate(raw))
    return configs
