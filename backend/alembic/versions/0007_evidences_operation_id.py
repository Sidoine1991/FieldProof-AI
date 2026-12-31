"""Add evidences.operation_id if missing (sync offline receipts).

Revision ID: 0007_evidences_op
Caller: `alembic upgrade head` (ops); runtime also patched by
app.db.ensure_sqlite_schema_patches via init_db / main lifespan.
No prior 0007 migration — same purpose not covered by 0001–0006.
Writes: evidences.operation_id (+ unique). Reads: existing evidences rows.
User: « Continu » — E2E photo sync (column operation_id missing).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_evidences_op"
down_revision: Union[str, None] = "0006_phase5_p0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table("evidences"):
        return
    cols = {c["name"] for c in insp.get_columns("evidences")}
    if "operation_id" not in cols:
        op.add_column(
            "evidences",
            sa.Column("operation_id", sa.String(36), nullable=True),
        )
        op.execute(
            sa.text(
                "UPDATE evidences SET operation_id = id "
                "WHERE operation_id IS NULL"
            )
        )
        try:
            op.create_unique_constraint(
                "uq_evidences_operation_id", "evidences", ["operation_id"]
            )
        except Exception:
            op.create_index(
                "ix_evidences_operation_id",
                "evidences",
                ["operation_id"],
                unique=True,
            )


def downgrade() -> None:
    # Keep column — dropping UNIQUE/data is unsafe for synced clients.
    pass
