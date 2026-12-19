"""Create metadata tables for datasets, investigations, and reports.

Revision ID: 0001_initial_metadata
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_metadata"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the metadata schema and lookup indexes."""
    op.create_table(
        "datasets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_location", sa.String(length=1024), nullable=False),
        sa.Column("file_format", sa.String(length=16), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=True),
        sa.Column("column_count", sa.Integer(), nullable=True),
        sa.Column("schema_metadata", sa.JSON(), nullable=False),
        sa.Column("profiling_status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_datasets_profiling_status", "datasets", ["profiling_status"])

    op.create_table(
        "investigations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("dataset_id", sa.Uuid(), sa.ForeignKey("datasets.id"), nullable=False),
        sa.Column("user_query", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("workflow_state", sa.JSON(), nullable=False),
        sa.Column("findings", sa.JSON(), nullable=False),
        sa.Column("execution_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_investigations_dataset_id", "investigations", ["dataset_id"])
    op.create_index("ix_investigations_status", "investigations", ["status"])

    op.create_table(
        "reports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("investigation_id", sa.Uuid(), sa.ForeignKey("investigations.id"), nullable=False),
        sa.Column("report_format", sa.String(length=16), nullable=False),
        sa.Column("storage_location", sa.String(length=1024), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_reports_investigation_id", "reports", ["investigation_id"])
    op.create_index("ix_reports_status", "reports", ["status"])


def downgrade() -> None:
    """Drop the metadata schema in dependency order."""
    op.drop_index("ix_reports_status", table_name="reports")
    op.drop_index("ix_reports_investigation_id", table_name="reports")
    op.drop_table("reports")
    op.drop_index("ix_investigations_status", table_name="investigations")
    op.drop_index("ix_investigations_dataset_id", table_name="investigations")
    op.drop_table("investigations")
    op.drop_index("ix_datasets_profiling_status", table_name="datasets")
    op.drop_table("datasets")
