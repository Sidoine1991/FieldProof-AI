"""Finance analytique: budgets, lines, commitments, expenses, payments.

Revision ID: 0002_finance
Caller: `alembic upgrade head`. down_revision: 0001_auth_audit.
Tables: budgets, budget_versions, budget_lines, commitments, expenses, payments.
User: « CONINU » Phase 2.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_finance"
down_revision: Union[str, None] = "0001_auth_audit"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "budgets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id")),
        sa.Column(
            "convention_id", sa.String(36), sa.ForeignKey("conventions.id")
        ),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("currency", sa.String(8), nullable=False, server_default="XOF"),
        sa.Column("status", sa.String(40), nullable=False, server_default="draft"),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_table(
        "budget_versions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "budget_id",
            sa.String(36),
            sa.ForeignKey("budgets.id"),
            nullable=False,
        ),
        sa.Column("version_label", sa.String(64), nullable=False),
        sa.Column("is_current", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("notes", sa.Text()),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_table(
        "budget_lines",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "budget_version_id",
            sa.String(36),
            sa.ForeignKey("budget_versions.id"),
            nullable=False,
        ),
        sa.Column("ptba_node_id", sa.String(36), sa.ForeignKey("ptba_nodes.id")),
        sa.Column("code", sa.String(64)),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("nature", sa.String(64)),
        sa.Column(
            "amount_planned", sa.Float(), nullable=False, server_default="0"
        ),
        sa.Column("currency", sa.String(8), nullable=False, server_default="XOF"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "commitments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column(
            "budget_line_id",
            sa.String(36),
            sa.ForeignKey("budget_lines.id"),
            nullable=False,
        ),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(8), nullable=False, server_default="XOF"),
        sa.Column("committed_at", sa.Date()),
        sa.Column("status", sa.String(40), nullable=False, server_default="open"),
        sa.Column("notes", sa.Text()),
    )
    op.create_table(
        "expenses",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column(
            "budget_line_id",
            sa.String(36),
            sa.ForeignKey("budget_lines.id"),
            nullable=False,
        ),
        sa.Column(
            "commitment_id", sa.String(36), sa.ForeignKey("commitments.id")
        ),
        sa.Column(
            "activity_id",
            sa.String(36),
            sa.ForeignKey("activity_realizations.id"),
        ),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(8), nullable=False, server_default="XOF"),
        sa.Column("expense_date", sa.Date()),
        sa.Column(
            "status", sa.String(40), nullable=False, server_default="recorded"
        ),
        sa.Column("notes", sa.Text()),
    )
    op.create_table(
        "payments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("expense_id", sa.String(36), sa.ForeignKey("expenses.id")),
        sa.Column(
            "commitment_id", sa.String(36), sa.ForeignKey("commitments.id")
        ),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(8), nullable=False, server_default="XOF"),
        sa.Column("paid_at", sa.Date()),
        sa.Column("status", sa.String(40), nullable=False, server_default="paid"),
        sa.Column("notes", sa.Text()),
    )
    op.create_index("idx_budgets_org", "budgets", ["organization_id"])
    op.create_index(
        "idx_budget_lines_version", "budget_lines", ["budget_version_id"]
    )
    op.create_index("idx_expenses_line", "expenses", ["budget_line_id"])
    op.create_index("idx_payments_expense", "payments", ["expense_id"])


def downgrade() -> None:
    op.drop_index("idx_payments_expense", table_name="payments")
    op.drop_index("idx_expenses_line", table_name="expenses")
    op.drop_index("idx_budget_lines_version", table_name="budget_lines")
    op.drop_index("idx_budgets_org", table_name="budgets")
    op.drop_table("payments")
    op.drop_table("expenses")
    op.drop_table("commitments")
    op.drop_table("budget_lines")
    op.drop_table("budget_versions")
    op.drop_table("budgets")
