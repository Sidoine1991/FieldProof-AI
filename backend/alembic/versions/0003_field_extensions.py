"""Phase 3: beneficiaries, attendance, form templates/submissions.

Revision ID: 0003_field_ext
Caller: `alembic upgrade head`. down_revision: 0002_finance.
No prior 0003 migration. Schemas: beneficiaries, attendance,
form_templates, form_submissions. User: « OK CONINU » Phase 3.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_field_ext"
down_revision: Union[str, None] = "0002_finance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "beneficiaries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id")),
        sa.Column("external_code", sa.String(64)),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("sex", sa.String(16)),
        sa.Column("birth_year", sa.Integer()),
        sa.Column("locality", sa.String(255)),
        sa.Column("status", sa.String(40), nullable=False, server_default="active"),
        sa.Column("notes", sa.Text()),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_table(
        "attendance",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column(
            "activity_id",
            sa.String(36),
            sa.ForeignKey("activity_realizations.id"),
            nullable=False,
        ),
        sa.Column(
            "beneficiary_id",
            sa.String(36),
            sa.ForeignKey("beneficiaries.id"),
            nullable=False,
        ),
        sa.Column("present", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("role_label", sa.String(64)),
        sa.Column("notes", sa.Text()),
        sa.Column(
            "recorded_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint("activity_id", "beneficiary_id"),
    )
    op.create_table(
        "form_templates",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id")),
        sa.Column("code", sa.String(64), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column(
            "version_label", sa.String(32), nullable=False, server_default="1"
        ),
        sa.Column("schema_json", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_table(
        "form_submissions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column(
            "template_id",
            sa.String(36),
            sa.ForeignKey("form_templates.id"),
            nullable=False,
        ),
        sa.Column(
            "activity_id",
            sa.String(36),
            sa.ForeignKey("activity_realizations.id"),
        ),
        sa.Column(
            "beneficiary_id",
            sa.String(36),
            sa.ForeignKey("beneficiaries.id"),
        ),
        sa.Column("operation_id", sa.String(36), unique=True),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(), nullable=False),
        sa.Column("device_id", sa.String(100)),
        sa.Column(
            "sync_status", sa.String(40), nullable=False, server_default="synced"
        ),
        sa.Column(
            "server_received_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("idx_beneficiaries_org", "beneficiaries", ["organization_id"])
    op.create_index("idx_attendance_activity", "attendance", ["activity_id"])
    op.create_index("idx_form_templates_org", "form_templates", ["organization_id"])
    op.create_index("idx_form_submissions_tpl", "form_submissions", ["template_id"])


def downgrade() -> None:
    op.drop_index("idx_form_submissions_tpl", table_name="form_submissions")
    op.drop_index("idx_form_templates_org", table_name="form_templates")
    op.drop_index("idx_attendance_activity", table_name="attendance")
    op.drop_index("idx_beneficiaries_org", table_name="beneficiaries")
    op.drop_table("form_submissions")
    op.drop_table("form_templates")
    op.drop_table("attendance")
    op.drop_table("beneficiaries")
