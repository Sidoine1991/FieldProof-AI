"""Org Intelligence: donor_deliverables, community_feedback.

Revision ID: 0005_org_intel
Caller: `alembic upgrade head`. down_revision: 0004_phase4.
No prior 0005 migration. Schemas: donor_deliverables, community_feedback.
User: « oui vas » Organization Intelligence + reporting bailleur + feedback.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_org_intel"
down_revision: Union[str, None] = "0004_phase4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "donor_deliverables",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column(
            "convention_id", sa.String(36), sa.ForeignKey("conventions.id")
        ),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id")),
        sa.Column("donor_label", sa.String(255)),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("report_type", sa.String(64)),
        sa.Column("due_date", sa.Date()),
        sa.Column(
            "status", sa.String(40), nullable=False, server_default="planned"
        ),
        sa.Column("notes", sa.Text()),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_table(
        "community_feedback",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id")),
        sa.Column("locality", sa.String(255)),
        sa.Column(
            "channel", sa.String(64), nullable=False, server_default="field"
        ),
        sa.Column(
            "category", sa.String(64), nullable=False, server_default="general"
        ),
        sa.Column("sentiment", sa.String(40)),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column(
            "status", sa.String(40), nullable=False, server_default="open"
        ),
        sa.Column("reported_at", sa.DateTime()),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "idx_donor_deliverables_org", "donor_deliverables", ["organization_id"]
    )
    op.create_index(
        "idx_community_feedback_org", "community_feedback", ["organization_id"]
    )


def downgrade() -> None:
    op.drop_index("idx_community_feedback_org", table_name="community_feedback")
    op.drop_index("idx_donor_deliverables_org", table_name="donor_deliverables")
    op.drop_table("community_feedback")
    op.drop_table("donor_deliverables")
