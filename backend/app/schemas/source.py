from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    name: str
    scope: str
    state: str | None
    base_url: str
    enabled: bool
    legal_review_status: str
    last_scraped_at: datetime | None
