"""Phase 5 P0: deliverable_requirements, money NUMERIC, one current budget.

Revision ID: 0006_phase5_p0
Caller: `alembic upgrade head`. down_revision: 0005_org_intel.
No prior 0006 migration. Schemas: deliverable_requirements;
uq_budget_versions_one_current; Postgres ALTER money → NUMERIC(18,2).
User: « CONTINU » / « FAIS LE » Phase 5 P0.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_phase5_p0"
down_revision: Union[str, None] = "0005_org_intel"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "deliverable_requirements",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column(
            "deliverable_id",
            sa.String(36),
            sa.ForeignKey("donor_deliverables.id"),
            nullable=False,
        ),
        sa.Column("requirement_key", sa.String(64), nullable=False),
        sa.Column("label", sa.String(255), nullable=False),
        sa.Column("min_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "idx_deliverable_reqs_deliv",
        "deliverable_requirements",
        ["deliverable_id"],
    )
    op.execute(
        sa.text(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS uq_budget_versions_one_current
            ON budget_versions(budget_id) WHERE is_current = 1
            """
        )
    )
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table, col in (
            ("budget_lines", "amount_planned"),
            ("commitments", "amount"),
            ("expenses", "amount"),
            ("payments", "amount"),
        ):
            op.execute(
                sa.text(
                    f"ALTER TABLE {table} ALTER COLUMN {col} "
                    f"TYPE NUMERIC(18,2) USING {col}::numeric"
                )
            )


def downgrade() -> None:
    op.execute(sa.text("DROP INDEX IF EXISTS uq_budget_versions_one_current"))
    op.drop_index(
        "idx_deliverable_reqs_deliv", table_name="deliverable_requirements"
    )
    op.drop_table("deliverable_requirements")
