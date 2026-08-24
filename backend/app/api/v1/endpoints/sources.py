from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DbSession
from app.db.models.source import Source
from app.schemas.source import SourceRead

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("", response_model=list[SourceRead])
async def list_sources(db: DbSession) -> list[Source]:
    result = await db.scalars(select(Source).order_by(Source.scope, Source.name))
    return list(result)
