"""Link each reply to its preceding investigation without changing existing answers."""

import sqlalchemy as sa
from alembic import op

revision = "0002_investigation_replies"
down_revision = "0001_initial_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Treat existing investigations as conversation roots."""
    with op.batch_alter_table("investigations") as batch:
        batch.add_column(sa.Column("parent_id", sa.Uuid(), nullable=True))
        batch.create_foreign_key("fk_investigation_parent", "investigations", ["parent_id"], ["id"])
        batch.create_index("ix_investigations_parent_id", ["parent_id"])


def downgrade() -> None:
    """Keep the individual investigations when unlinking replies."""
    with op.batch_alter_table("investigations") as batch:
        batch.drop_index("ix_investigations_parent_id")
        batch.drop_constraint("fk_investigation_parent", type_="foreignkey")
        batch.drop_column("parent_id")
