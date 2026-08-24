import argparse
import asyncio
import json

from app.core.config import settings
from app.ingestion.config import load_source_configs
from app.ingestion.service import IngestionService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="SarkariCopilot ingestion commands")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="List configured public-data sources")
    run = subparsers.add_parser("run", help="Run one approved/enabled source connector")
    run.add_argument("--source", required=True, help="Source key, e.g. upsc")
    run.add_argument("--limit", type=int, default=None, help="Optional maximum discovered items")
    run.add_argument("--no-documents", action="store_true", help="Discover/archive listing only")
    return parser


def list_sources() -> None:
    configs = load_source_configs(settings.source_config_dir)
    rows = [
        {
            "key": config.key,
            "connector": config.scrape.connector,
            "enabled": config.enabled,
            "legal_review": config.legal_review.status,
            "listing_url": str(config.scrape.listing_url) if config.scrape.listing_url else None,
        }
        for config in configs
    ]
    print(json.dumps(rows, indent=2))


async def run_source(source: str, *, limit: int | None, download_documents: bool) -> None:
    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        summary = await IngestionService(db).run(
            source,
            limit=limit,
            download_documents=download_documents,
        )
    print(json.dumps(summary.as_dict(), indent=2))
    if summary.status == "failed":
        raise SystemExit(1)


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "list":
        list_sources()
        return
    asyncio.run(
        run_source(
            args.source,
            limit=args.limit,
            download_documents=not args.no_documents,
        )
    )


if __name__ == "__main__":
    main()
