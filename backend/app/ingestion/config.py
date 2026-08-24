from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import yaml
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator


class LegalReview(BaseModel):
    status: Literal["pending", "approved", "blocked"] = "pending"
    robots_url: HttpUrl | None = None
    reviewed_at: str | None = None
    notes: str | None = None


class ScrapeSettings(BaseModel):
    connector: Literal["generic_html", "upsc_recruitment"] = "generic_html"
    listing_url: HttpUrl | None = None
    request_delay_seconds: float = Field(default=2.0, ge=0.25, le=60.0)
    max_concurrency: int = Field(default=1, ge=1, le=5)
    request_timeout_seconds: float = Field(default=30.0, ge=5.0, le=120.0)
    max_retries: int = Field(default=3, ge=0, le=8)
    max_pages: int = Field(default=1, ge=1, le=100)
    max_items_per_run: int = Field(default=100, ge=1, le=5000)
    max_download_bytes: int = Field(default=25_000_000, ge=100_000, le=250_000_000)

    # Generic HTML connector selectors. UPSC uses a source-specific parser because
    # the advertisement title and PDF link are presented as neighboring elements.
    listing_selector: str | None = None
    item_selector: str | None = None
    title_selector: str | None = None
    detail_link_selector: str | None = None
    document_link_selector: str | None = None
    external_id_regex: str | None = None
    pagination_selector: str | None = None

    @model_validator(mode="after")
    def validate_generic_html(self) -> "ScrapeSettings":
        if self.connector == "generic_html" and self.listing_url and not self.item_selector:
            # A config may intentionally remain incomplete while the source is disabled.
            return self
        return self


class SourceConfig(BaseModel):
    key: str
    name: str
    scope: Literal["central", "state"]
    state: str | None = None
    base_url: HttpUrl
    enabled: bool = False
    allowed_hosts: list[str] = Field(default_factory=list)
    respect_robots_txt: bool = True
    robots_fail_closed: bool = True
    legal_review: LegalReview = Field(default_factory=LegalReview)
    scrape: ScrapeSettings = Field(default_factory=ScrapeSettings)

    @field_validator("allowed_hosts")
    @classmethod
    def normalize_hosts(cls, values: list[str]) -> list[str]:
        return sorted({value.strip().lower() for value in values if value.strip()})

    @model_validator(mode="after")
    def populate_allowed_hosts(self) -> "SourceConfig":
        base_host = urlparse(str(self.base_url)).hostname
        if base_host and base_host.lower() not in self.allowed_hosts:
            self.allowed_hosts.append(base_host.lower())
            self.allowed_hosts.sort()
        return self


def load_source_configs(config_dir: Path) -> list[SourceConfig]:
    configs: list[SourceConfig] = []
    for path in sorted(config_dir.glob("*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        configs.append(SourceConfig.model_validate(raw))
    return configs


def load_source_config(config_dir: Path, key: str) -> SourceConfig:
    path = config_dir / f"{key}.yaml"
    if not path.exists():
        raise KeyError(f"Unknown source config: {key}")
    return SourceConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
