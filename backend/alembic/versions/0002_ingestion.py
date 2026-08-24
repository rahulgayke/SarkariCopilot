"""Add ingestion runs, items and raw artifacts.

Revision ID: 0002_ingestion
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_ingestion"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ingestion_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="running"),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("discovered_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("new_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("downloaded_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("skipped_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "error_summary",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.ForeignKeyConstraint(["source_id"], ["sources.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ingestion_runs_source_id", "ingestion_runs", ["source_id"])
    op.create_index("ix_ingestion_runs_status", "ingestion_runs", ["status"])

    op.create_table(
        "raw_artifacts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ingestion_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("artifact_kind", sa.String(length=32), nullable=False),
        sa.Column("canonical_url", sa.Text(), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("content_type", sa.String(length=160), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("storage_path", sa.Text(), nullable=False),
        sa.Column("sidecar_path", sa.Text(), nullable=False),
        sa.Column("http_etag", sa.Text(), nullable=True),
        sa.Column("http_last_modified", sa.Text(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "metadata_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.ForeignKeyConstraint(["source_id"], ["sources.id"]),
        sa.ForeignKeyConstraint(["ingestion_run_id"], ["ingestion_runs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_id", "canonical_url", "content_sha256", name="uq_raw_artifact_source_url_hash"
        ),
    )
    op.create_index("ix_raw_artifacts_source_id", "raw_artifacts", ["source_id"])
    op.create_index("ix_raw_artifacts_ingestion_run_id", "raw_artifacts", ["ingestion_run_id"])
    op.create_index("ix_raw_artifacts_content_sha256", "raw_artifacts", ["content_sha256"])

    op.create_table(
        "ingestion_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("external_id", sa.String(length=200), nullable=True),
        sa.Column("title", sa.String(length=800), nullable=False),
        sa.Column("detail_url", sa.Text(), nullable=False),
        sa.Column("document_url", sa.Text(), nullable=True),
        sa.Column("discovery_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="discovered"),
        sa.Column("published_at_text", sa.String(length=120), nullable=True),
        sa.Column("raw_detail_artifact_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("raw_document_artifact_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "metadata_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["source_id"], ["sources.id"]),
        sa.ForeignKeyConstraint(["raw_detail_artifact_id"], ["raw_artifacts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["raw_document_artifact_id"], ["raw_artifacts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_id", "discovery_hash", name="uq_ingestion_item_source_hash"),
    )
    op.create_index("ix_ingestion_items_source_id", "ingestion_items", ["source_id"])
    op.create_index("ix_ingestion_items_external_id", "ingestion_items", ["external_id"])
    op.create_index("ix_ingestion_items_discovery_hash", "ingestion_items", ["discovery_hash"])
    op.create_index("ix_ingestion_items_status", "ingestion_items", ["status"])


def downgrade() -> None:
    op.drop_index("ix_ingestion_items_status", table_name="ingestion_items")
    op.drop_index("ix_ingestion_items_discovery_hash", table_name="ingestion_items")
    op.drop_index("ix_ingestion_items_external_id", table_name="ingestion_items")
    op.drop_index("ix_ingestion_items_source_id", table_name="ingestion_items")
    op.drop_table("ingestion_items")
    op.drop_index("ix_raw_artifacts_content_sha256", table_name="raw_artifacts")
    op.drop_index("ix_raw_artifacts_ingestion_run_id", table_name="raw_artifacts")
    op.drop_index("ix_raw_artifacts_source_id", table_name="raw_artifacts")
    op.drop_table("raw_artifacts")
    op.drop_index("ix_ingestion_runs_status", table_name="ingestion_runs")
    op.drop_index("ix_ingestion_runs_source_id", table_name="ingestion_runs")
    op.drop_table("ingestion_runs")
