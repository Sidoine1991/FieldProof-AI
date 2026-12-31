"""Phase 4: report_approvals, alerts, ai_runs.

Revision ID: 0004_phase4
Caller: `alembic upgrade head`. down_revision: 0003_field_ext.
No prior 0004 migration. Schemas: report_approvals, alerts, ai_runs.
User: « CONINU » Phase 4.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_phase4"
down_revision: Union[str, None] = "0003_field_ext"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "report_approvals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column(
            "report_id", sa.String(36), sa.ForeignKey("reports.id"), nullable=False
        ),
        sa.Column("from_status", sa.String(40), nullable=False),
        sa.Column("to_status", sa.String(40), nullable=False),
        sa.Column("user_id", sa.String(36)),
        sa.Column("notes", sa.Text()),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_table(
        "alerts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("severity", sa.String(16), nullable=False, server_default="warn"),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column(
            "source_kind", sa.String(64), nullable=False, server_default="scan"
        ),
        sa.Column("entity_type", sa.String(64)),
        sa.Column("entity_id", sa.String(36)),
        sa.Column("status", sa.String(40), nullable=False, server_default="open"),
        sa.Column("fingerprint", sa.String(128)),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("resolved_at", sa.DateTime()),
    )
    op.create_table(
        "ai_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("user_id", sa.String(36)),
        sa.Column("assistant_key", sa.String(64), nullable=False),
        sa.Column("period_label", sa.String(64)),
        sa.Column("query_text", sa.Text()),
        sa.Column("response_json", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float()),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "idx_report_approvals_report", "report_approvals", ["report_id"]
    )
    op.create_index("idx_alerts_org_status", "alerts", ["organization_id", "status"])
    op.create_index("idx_ai_runs_org", "ai_runs", ["organization_id"])


def downgrade() -> None:
    op.drop_index("idx_ai_runs_org", table_name="ai_runs")
    op.drop_index("idx_alerts_org_status", table_name="alerts")
    op.drop_index("idx_report_approvals_report", table_name="report_approvals")
    op.drop_table("ai_runs")
    op.drop_table("alerts")
    op.drop_table("report_approvals")
