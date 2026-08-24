import asyncio

from sqlalchemy.dialects.postgresql import insert

from app.core.config import settings
from app.db.models.source import Source
from app.db.session import AsyncSessionLocal
from app.ingestion.config import load_source_configs


async def seed_sources() -> None:
    configs = load_source_configs(settings.source_config_dir)
    async with AsyncSessionLocal() as db:
        for config in configs:
            payload = config.model_dump(mode="json")
            statement = insert(Source).values(
                key=config.key,
                name=config.name,
                scope=config.scope,
                state=config.state,
                base_url=str(config.base_url),
                enabled=config.enabled,
                legal_review_status=config.legal_review.status,
                scrape_config=payload,
            )
            statement = statement.on_conflict_do_update(
                index_elements=[Source.key],
                set_={
                    "name": config.name,
                    "scope": config.scope,
                    "state": config.state,
                    "base_url": str(config.base_url),
                    "enabled": config.enabled,
                    "legal_review_status": config.legal_review.status,
                    "scrape_config": payload,
                },
            )
            await db.execute(statement)
        await db.commit()
    print(f"Seeded {len(configs)} source definitions")


if __name__ == "__main__":
    asyncio.run(seed_sources())
