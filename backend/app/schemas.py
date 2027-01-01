"""Pydantic API contracts for the full M&E architecture.

Callers: routers/catalog.py, frameworks.py, ptba.py, sync.py, reports.py
(request bodies). Replaces inline models formerly in main.py L47-77.
No prior schemas.py. Maps to tables in db.SCHEMA_SQL.
User: "vas propre… architecture comple… données… demos" — no real data.
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class OrganizationIn(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)
    org_type: str = "ngo"
    country_code: str | None = None


class DonorIn(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)


class ConventionIn(BaseModel):
    organization_id: UUID
    donor_id: UUID | None = None
    code: str
    title: str
    start_date: date | None = None
    end_date: date | None = None
    amount_total: float | None = None
    currency: str = "XOF"
    status: str = "active"
    performance_pass_score: float = 14
    performance_max_score: float = 20
    notes: str | None = None


class ProjectIn(BaseModel):
    organization_id: UUID
    convention_id: UUID | None = None
    org_unit_id: UUID | None = None
    code: str
    title: str
    description: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: str = "active"
    sector: str | None = None
    location_label: str | None = None


class FrameworkIn(BaseModel):
    organization_id: UUID
    project_id: UUID | None = None
    convention_id: UUID | None = None
    name: str
    scope: str = "project"
    vocabulary_json: str | None = None


class RfNodeIn(BaseModel):
    framework_id: UUID
    parent_id: UUID | None = None
    level_key: str
    code: str | None = None
    title: str
    description: str | None = None
    sort_order: int = 0


class IndicatorIn(BaseModel):
    framework_id: UUID
    rf_node_id: UUID | None = None
    code: str
    name: str
    indicator_type: str = "quantitative"
    unit: str | None = None
    baseline_value: float | None = None
    baseline_year: int | None = None
    is_corporate: bool = False
    definition: str | None = None
    data_source: str | None = None
    max_score: float | None = None


class IndicatorTargetIn(BaseModel):
    indicator_id: UUID
    period_label: str
    target_value: float | None = None
    disaggregation_json: str | None = None


class IndicatorValueIn(BaseModel):
    indicator_id: UUID
    period_label: str
    actual_value: float | None = None
    is_cumulative: bool = True
    source_kind: str = "manual"
    notes: str | None = None


class PtbaIn(BaseModel):
    organization_id: UUID
    project_id: UUID | None = None
    convention_id: UUID | None = None
    year: int
    title: str
    currency: str = "XOF"
    total_budget: float | None = None
    status: str = "draft"


class PtbaNodeIn(BaseModel):
    ptba_id: UUID
    parent_id: UUID | None = None
    level_key: str  # os | result | action | activity
    code: str | None = None
    title: str
    iov: str | None = None
    unit: str | None = None
    responsible: str | None = None
    other_actors: str | None = None
    amount: float | None = None
    funding_source: str | None = None
    rf_node_id: UUID | None = None
    sort_order: int = 0


class ActivitySyncIn(BaseModel):
    operation_id: UUID
    activity_id: UUID
    organization_id: UUID
    project_id: UUID | None = None
    ptba_node_id: UUID  # Phase 2: liaison PTBA obligatoire
    title: str = Field(min_length=2, max_length=200)
    description: str | None = None
    activity_date: datetime
    client_created_at: datetime
    device_id: str = Field(min_length=1, max_length=100)
    latitude: float | None = None
    longitude: float | None = None
    gps_accuracy_m: float | None = None


class EvidenceSyncIn(BaseModel):
    operation_id: UUID
    evidence_id: UUID
    activity_id: UUID
    organization_id: UUID
    file_name: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=1, max_length=100)
    size_bytes: int = Field(ge=0)
    content_sha256: str = Field(min_length=64, max_length=64)
    captured_at: datetime
    client_created_at: datetime
    device_id: str = Field(min_length=1, max_length=100)
    latitude: float | None = None
    longitude: float | None = None
    gps_accuracy_m: float | None = None
    content_base64: str | None = None


class ReportIn(BaseModel):
    organization_id: UUID
    project_id: UUID | None = None
    convention_id: UUID | None = None
    report_type: str
    period_label: str
    title: str
    status: str = "draft"
    payload_json: str | None = None


class EvidenceReviewIn(BaseModel):
    review_status: str = Field(
        pattern="^(validated|rejected|needs_info|collected|duplicate_suspect)$"
    )
    notes: str | None = None


class ImportPayloadIn(BaseModel):
    """JSON rows or raw CSV text for admin imports (no real D: files)."""

    organization_id: UUID
    format: str = "json"  # json | csv
    rows: list[dict] | None = None
    csv_text: str | None = None


class ReportGenerateIn(BaseModel):
    organization_id: UUID
    project_id: UUID | None = None
    convention_id: UUID | None = None
    report_type: str = "quarterly"
    period_label: str
    title: str | None = None
    run_ai: bool = True


class BudgetIn(BaseModel):
    organization_id: UUID
    project_id: UUID | None = None
    convention_id: UUID | None = None
    year: int
    title: str
    currency: str = "XOF"
    status: str = "draft"


class BudgetLineIn(BaseModel):
    budget_version_id: UUID
    ptba_node_id: UUID | None = None
    code: str | None = None
    title: str
    nature: str | None = None
    amount_planned: float = Field(ge=0, default=0)
    currency: str = "XOF"
    sort_order: int = 0


class CommitmentIn(BaseModel):
    organization_id: UUID
    budget_line_id: UUID
    title: str
    amount: float = Field(gt=0)
    currency: str = "XOF"
    committed_at: date | None = None
    status: str = "open"
    notes: str | None = None


class ExpenseIn(BaseModel):
    organization_id: UUID
    budget_line_id: UUID
    commitment_id: UUID | None = None
    activity_id: UUID | None = None
    title: str
    amount: float = Field(gt=0)
    currency: str = "XOF"
    expense_date: date | None = None
    status: str = "recorded"
    notes: str | None = None


class PaymentIn(BaseModel):
    organization_id: UUID
    expense_id: UUID | None = None
    commitment_id: UUID | None = None
    amount: float = Field(gt=0)
    currency: str = "XOF"
    paid_at: date | None = None
    status: str = "paid"
    notes: str | None = None


class BeneficiaryIn(BaseModel):
    organization_id: UUID
    project_id: UUID | None = None
    external_code: str | None = None
    full_name: str = Field(min_length=2, max_length=255)
    sex: str | None = None
    birth_year: int | None = None
    locality: str | None = None
    status: str = "active"
    notes: str | None = None


class AttendanceIn(BaseModel):
    organization_id: UUID
    activity_id: UUID
    beneficiary_id: UUID
    present: bool = True
    role_label: str | None = None
    notes: str | None = None


class FormTemplateIn(BaseModel):
    organization_id: UUID
    project_id: UUID | None = None
    code: str = Field(min_length=2, max_length=64)
    title: str = Field(min_length=2, max_length=255)
    version_label: str = "1"
    form_schema: str  # JSON schema text (stored as schema_json)
    is_active: bool = True


class FormSubmissionIn(BaseModel):
    organization_id: UUID
    template_id: UUID
    activity_id: UUID | None = None
    beneficiary_id: UUID | None = None
    operation_id: UUID | None = None
    payload_json: str
    submitted_at: datetime
    device_id: str | None = None


class IndicatorComputeIn(BaseModel):
    organization_id: UUID
    period_label: str = Field(min_length=2, max_length=64)
    project_id: UUID | None = None
    framework_id: UUID | None = None


class ReportTransitionIn(BaseModel):
    to_status: str = Field(
        pattern="^(draft|in_review|approved|rejected|published)$"
    )
    notes: str | None = None


class AlertAckIn(BaseModel):
    status: str = Field(pattern="^(acknowledged|closed|open)$")
    notes: str | None = None


class AiAssistIn(BaseModel):
    organization_id: UUID
    period_label: str | None = "2026-T1"
    query: str | None = None
    project_id: UUID | None = None
    convention_id: UUID | None = None


class DonorDeliverableIn(BaseModel):
    organization_id: UUID
    convention_id: UUID | None = None
    project_id: UUID | None = None
    donor_label: str | None = None
    title: str = Field(min_length=2, max_length=255)
    report_type: str | None = None
    due_date: date | None = None
    status: str = Field(
        default="planned",
        pattern="^(planned|due|overdue|submitted|accepted)$",
    )
    notes: str | None = None


class DonorDeliverableStatusIn(BaseModel):
    status: str = Field(
        pattern="^(planned|due|overdue|submitted|accepted)$"
    )


class DeliverableRequirementIn(BaseModel):
    """Caller: orgintel POST .../requirements. User: « CONTINU » Phase 5 P0."""

    requirement_key: str = Field(
        pattern=(
            "^(evidence_validated|indicator_actual|"
            "report_approved|payment_recorded)$"
        )
    )
    label: str | None = None
    min_count: int = Field(default=1, ge=1, le=1000)
    sort_order: int = Field(default=0, ge=0)


class CommunityFeedbackIn(BaseModel):
    organization_id: UUID
    project_id: UUID | None = None
    locality: str | None = None
    channel: str = "field"
    category: str = "general"
    sentiment: str | None = None
    message: str = Field(min_length=2)
    status: str = Field(
        default="open",
        pattern="^(open|in_progress|resolved|closed)$",
    )
    reported_at: datetime | None = None


class CommunityFeedbackStatusIn(BaseModel):
    status: str = Field(pattern="^(open|in_progress|resolved|closed)$")


class LlmProviderValidateIn(BaseModel):
    """Body for POST /api/v1/ai/providers/validate (BYOK)."""

    provider: str = Field(min_length=2, max_length=32)
    api_key: str = Field(min_length=8, max_length=512)


class BeneficiaryUpdateIn(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    external_code: str | None = None
    locality: str | None = None
    status: str | None = None
    notes: str | None = None
    sex: str | None = None
    birth_year: int | None = None


class BudgetLineUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    code: str | None = None
    amount_planned: float | None = Field(default=None, ge=0)


class IndicatorActualUpdateIn(BaseModel):
    actual_value: float
    period_label: str = Field(min_length=2, max_length=64)
    notes: str | None = None
