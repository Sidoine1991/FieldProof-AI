"""Database engine and schema bootstrap. Used by routers and seed_demo.

Caller: routers via fetch_*/execute, main.init_db, seed_demo, tests rebind_engine.
Existing sole DB module. SCHEMA_SQL creates tables; dates: CURRENT_TIMESTAMP.
User: « on a installer des agent claude… si les agents cursor echoe » + plan P0 tests.
"""

from sqlalchemy import create_engine, event, text

from app import config as app_config
from app.config import is_sqlite, settings

def _sqlite_connect_args() -> dict:
    # timeout (s): wait on locked DB instead of failing fast / wedging callers.
    return {"check_same_thread": False, "timeout": 30}


engine = create_engine(
    settings.database_url,
    pool_pre_ping=not is_sqlite,
    connect_args=_sqlite_connect_args() if is_sqlite else {},
)


def _attach_sqlite_pragmas(eng) -> None:  # noqa: ANN001
    if not str(eng.url).startswith("sqlite"):
        return

    @event.listens_for(eng, "connect")
    def _sqlite_on_connect(dbapi_conn, _connection_record) -> None:  # noqa: ANN001
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()


_attach_sqlite_pragmas(engine)


def rebind_engine() -> None:
    """Rebuild engine after reload_settings() (pytest isolation)."""
    global engine
    app_config.reload_settings()
    engine = create_engine(
        app_config.settings.database_url,
        pool_pre_ping=not app_config.is_sqlite,
        connect_args=(
            _sqlite_connect_args() if app_config.is_sqlite else {}
        ),
    )
    _attach_sqlite_pragmas(engine)


# Portable DDL (SQLite + PostgreSQL). Architecture only — no real org data.
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS organizations (
    id VARCHAR(36) PRIMARY KEY,
    code VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    org_type VARCHAR(64) NOT NULL DEFAULT 'ngo',
    country_code VARCHAR(8),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS org_units (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    parent_id VARCHAR(36),
    code VARCHAR(64) NOT NULL,
    name VARCHAR(255) NOT NULL,
    unit_type VARCHAR(64) NOT NULL DEFAULT 'office'
);

CREATE TABLE IF NOT EXISTS donors (
    id VARCHAR(36) PRIMARY KEY,
    code VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS conventions (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    donor_id VARCHAR(36) REFERENCES donors(id),
    code VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    start_date DATE,
    end_date DATE,
    amount_total DOUBLE PRECISION,
    currency VARCHAR(8) DEFAULT 'XOF',
    status VARCHAR(40) NOT NULL DEFAULT 'active',
    performance_pass_score DOUBLE PRECISION DEFAULT 14,
    performance_max_score DOUBLE PRECISION DEFAULT 20,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS projects (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    convention_id VARCHAR(36) REFERENCES conventions(id),
    org_unit_id VARCHAR(36) REFERENCES org_units(id),
    code VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    start_date DATE,
    end_date DATE,
    status VARCHAR(40) NOT NULL DEFAULT 'active',
    sector VARCHAR(128),
    location_label VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS results_frameworks (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    convention_id VARCHAR(36) REFERENCES conventions(id),
    name VARCHAR(255) NOT NULL,
    scope VARCHAR(40) NOT NULL DEFAULT 'project',
    vocabulary_json TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS rf_nodes (
    id VARCHAR(36) PRIMARY KEY,
    framework_id VARCHAR(36) NOT NULL REFERENCES results_frameworks(id),
    parent_id VARCHAR(36),
    level_key VARCHAR(40) NOT NULL,
    code VARCHAR(64),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS indicators (
    id VARCHAR(36) PRIMARY KEY,
    framework_id VARCHAR(36) NOT NULL REFERENCES results_frameworks(id),
    rf_node_id VARCHAR(36) REFERENCES rf_nodes(id),
    code VARCHAR(64) NOT NULL,
    name VARCHAR(500) NOT NULL,
    indicator_type VARCHAR(40) NOT NULL DEFAULT 'quantitative',
    unit VARCHAR(64),
    baseline_value DOUBLE PRECISION,
    baseline_year INTEGER,
    is_corporate INTEGER NOT NULL DEFAULT 0,
    definition TEXT,
    data_source TEXT,
    max_score DOUBLE PRECISION,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS indicator_targets (
    id VARCHAR(36) PRIMARY KEY,
    indicator_id VARCHAR(36) NOT NULL REFERENCES indicators(id),
    period_label VARCHAR(64) NOT NULL,
    target_value DOUBLE PRECISION,
    disaggregation_json TEXT
);

CREATE TABLE IF NOT EXISTS indicator_values (
    id VARCHAR(36) PRIMARY KEY,
    indicator_id VARCHAR(36) NOT NULL REFERENCES indicators(id),
    period_label VARCHAR(64) NOT NULL,
    actual_value DOUBLE PRECISION,
    is_cumulative INTEGER NOT NULL DEFAULT 1,
    source_kind VARCHAR(40) NOT NULL DEFAULT 'manual',
    notes TEXT,
    recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ptbas (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    convention_id VARCHAR(36) REFERENCES conventions(id),
    year INTEGER NOT NULL,
    title VARCHAR(255) NOT NULL,
    currency VARCHAR(8) DEFAULT 'XOF',
    total_budget DOUBLE PRECISION,
    status VARCHAR(40) NOT NULL DEFAULT 'draft'
);

CREATE TABLE IF NOT EXISTS ptba_nodes (
    id VARCHAR(36) PRIMARY KEY,
    ptba_id VARCHAR(36) NOT NULL REFERENCES ptbas(id),
    parent_id VARCHAR(36),
    level_key VARCHAR(40) NOT NULL,
    code VARCHAR(64),
    title VARCHAR(500) NOT NULL,
    iov VARCHAR(255),
    unit VARCHAR(64),
    responsible VARCHAR(255),
    other_actors TEXT,
    amount DOUBLE PRECISION,
    funding_source VARCHAR(255),
    rf_node_id VARCHAR(36) REFERENCES rf_nodes(id),
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS activity_realizations (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    ptba_node_id VARCHAR(36) REFERENCES ptba_nodes(id),
    operation_id VARCHAR(36) NOT NULL UNIQUE,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    activity_date TIMESTAMP NOT NULL,
    client_created_at TIMESTAMP NOT NULL,
    device_id VARCHAR(100) NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    gps_accuracy_m DOUBLE PRECISION,
    sync_status VARCHAR(40) NOT NULL DEFAULT 'synced',
    review_status VARCHAR(40) NOT NULL DEFAULT 'collected',
    server_received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    version INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS evidences (
    id VARCHAR(36) PRIMARY KEY,
    activity_id VARCHAR(36) NOT NULL REFERENCES activity_realizations(id),
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    operation_id VARCHAR(36) NOT NULL UNIQUE,
    file_name VARCHAR(255) NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    size_bytes INTEGER NOT NULL,
    content_sha256 VARCHAR(64) NOT NULL,
    captured_at TIMESTAMP NOT NULL,
    client_created_at TIMESTAMP NOT NULL,
    device_id VARCHAR(100) NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    gps_accuracy_m DOUBLE PRECISION,
    storage_key TEXT,
    duplicate_of VARCHAR(36),
    review_status VARCHAR(40) NOT NULL DEFAULT 'collected',
    server_received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sync_receipts (
    operation_id VARCHAR(36) PRIMARY KEY,
    entity_type VARCHAR(40) NOT NULL,
    entity_id VARCHAR(36) NOT NULL,
    received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reports (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    convention_id VARCHAR(36) REFERENCES conventions(id),
    report_type VARCHAR(40) NOT NULL,
    period_label VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'draft',
    payload_json TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    first_name VARCHAR(128),
    last_name VARCHAR(128),
    address TEXT,
    job_title VARCHAR(255),
    birth_year INTEGER,
    phone VARCHAR(64),
    country_code VARCHAR(8),
    password_hash VARCHAR(255) NOT NULL,
    email_verified_at TIMESTAMP,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS email_verification_codes (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id),
    code_hash VARCHAR(128) NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    consumed_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS memberships (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id),
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    roles_json TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_events (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36),
    user_id VARCHAR(36),
    action VARCHAR(64) NOT NULL,
    entity_type VARCHAR(64),
    entity_id VARCHAR(36),
    detail_json TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS budgets (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    convention_id VARCHAR(36) REFERENCES conventions(id),
    year INTEGER NOT NULL,
    title VARCHAR(255) NOT NULL,
    currency VARCHAR(8) NOT NULL DEFAULT 'XOF',
    status VARCHAR(40) NOT NULL DEFAULT 'draft',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS budget_versions (
    id VARCHAR(36) PRIMARY KEY,
    budget_id VARCHAR(36) NOT NULL REFERENCES budgets(id),
    version_label VARCHAR(64) NOT NULL,
    is_current INTEGER NOT NULL DEFAULT 1,
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS budget_lines (
    id VARCHAR(36) PRIMARY KEY,
    budget_version_id VARCHAR(36) NOT NULL REFERENCES budget_versions(id),
    ptba_node_id VARCHAR(36) REFERENCES ptba_nodes(id),
    code VARCHAR(64),
    title VARCHAR(500) NOT NULL,
    nature VARCHAR(64),
    amount_planned NUMERIC(18, 2) NOT NULL DEFAULT 0,
    currency VARCHAR(8) NOT NULL DEFAULT 'XOF',
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS commitments (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    budget_line_id VARCHAR(36) NOT NULL REFERENCES budget_lines(id),
    title VARCHAR(255) NOT NULL,
    amount NUMERIC(18, 2) NOT NULL,
    currency VARCHAR(8) NOT NULL DEFAULT 'XOF',
    committed_at DATE,
    status VARCHAR(40) NOT NULL DEFAULT 'open',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS expenses (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    budget_line_id VARCHAR(36) NOT NULL REFERENCES budget_lines(id),
    commitment_id VARCHAR(36) REFERENCES commitments(id),
    activity_id VARCHAR(36) REFERENCES activity_realizations(id),
    title VARCHAR(255) NOT NULL,
    amount NUMERIC(18, 2) NOT NULL,
    currency VARCHAR(8) NOT NULL DEFAULT 'XOF',
    expense_date DATE,
    status VARCHAR(40) NOT NULL DEFAULT 'recorded',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS payments (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    expense_id VARCHAR(36) REFERENCES expenses(id),
    commitment_id VARCHAR(36) REFERENCES commitments(id),
    amount NUMERIC(18, 2) NOT NULL,
    currency VARCHAR(8) NOT NULL DEFAULT 'XOF',
    paid_at DATE,
    status VARCHAR(40) NOT NULL DEFAULT 'paid',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS beneficiaries (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    external_code VARCHAR(64),
    full_name VARCHAR(255) NOT NULL,
    sex VARCHAR(16),
    birth_year INTEGER,
    locality VARCHAR(255),
    status VARCHAR(40) NOT NULL DEFAULT 'active',
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attendance (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    activity_id VARCHAR(36) NOT NULL REFERENCES activity_realizations(id),
    beneficiary_id VARCHAR(36) NOT NULL REFERENCES beneficiaries(id),
    present INTEGER NOT NULL DEFAULT 1,
    role_label VARCHAR(64),
    notes TEXT,
    recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (activity_id, beneficiary_id)
);

CREATE TABLE IF NOT EXISTS form_templates (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    code VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    version_label VARCHAR(32) NOT NULL DEFAULT '1',
    schema_json TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS form_submissions (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    template_id VARCHAR(36) NOT NULL REFERENCES form_templates(id),
    activity_id VARCHAR(36) REFERENCES activity_realizations(id),
    beneficiary_id VARCHAR(36) REFERENCES beneficiaries(id),
    operation_id VARCHAR(36) UNIQUE,
    payload_json TEXT NOT NULL,
    submitted_at TIMESTAMP NOT NULL,
    device_id VARCHAR(100),
    sync_status VARCHAR(40) NOT NULL DEFAULT 'synced',
    server_received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_projects_org ON projects(organization_id);
CREATE INDEX IF NOT EXISTS idx_budgets_org ON budgets(organization_id);
CREATE INDEX IF NOT EXISTS idx_budget_lines_version ON budget_lines(budget_version_id);
CREATE INDEX IF NOT EXISTS idx_expenses_line ON expenses(budget_line_id);
CREATE INDEX IF NOT EXISTS idx_payments_expense ON payments(expense_id);
CREATE INDEX IF NOT EXISTS idx_ptba_nodes_ptba ON ptba_nodes(ptba_id);
CREATE INDEX IF NOT EXISTS idx_indicators_fw ON indicators(framework_id);
CREATE INDEX IF NOT EXISTS idx_realizations_ptba ON activity_realizations(ptba_node_id);
CREATE INDEX IF NOT EXISTS idx_evidences_sha ON evidences(content_sha256);
CREATE INDEX IF NOT EXISTS idx_evidences_activity ON evidences(activity_id);
CREATE INDEX IF NOT EXISTS idx_memberships_user ON memberships(user_id);
CREATE INDEX IF NOT EXISTS idx_memberships_org ON memberships(organization_id);
CREATE INDEX IF NOT EXISTS idx_audit_org ON audit_events(organization_id);
CREATE TABLE IF NOT EXISTS report_approvals (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    report_id VARCHAR(36) NOT NULL REFERENCES reports(id),
    from_status VARCHAR(40) NOT NULL,
    to_status VARCHAR(40) NOT NULL,
    user_id VARCHAR(36),
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS alerts (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    severity VARCHAR(16) NOT NULL DEFAULT 'warn',
    category VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    source_kind VARCHAR(64) NOT NULL DEFAULT 'scan',
    entity_type VARCHAR(64),
    entity_id VARCHAR(36),
    status VARCHAR(40) NOT NULL DEFAULT 'open',
    fingerprint VARCHAR(128),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ai_runs (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    user_id VARCHAR(36),
    assistant_key VARCHAR(64) NOT NULL,
    period_label VARCHAR(64),
    query_text TEXT,
    response_json TEXT NOT NULL,
    confidence DOUBLE PRECISION,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS donor_deliverables (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    convention_id VARCHAR(36) REFERENCES conventions(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    donor_label VARCHAR(255),
    title VARCHAR(255) NOT NULL,
    report_type VARCHAR(64),
    due_date DATE,
    status VARCHAR(40) NOT NULL DEFAULT 'planned',
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS community_feedback (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    locality VARCHAR(255),
    channel VARCHAR(64) NOT NULL DEFAULT 'field',
    category VARCHAR(64) NOT NULL DEFAULT 'general',
    sentiment VARCHAR(40),
    message TEXT NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'open',
    reported_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS deliverable_requirements (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    deliverable_id VARCHAR(36) NOT NULL REFERENCES donor_deliverables(id),
    requirement_key VARCHAR(64) NOT NULL,
    label VARCHAR(255) NOT NULL,
    min_count INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_llm_keys (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id),
    provider VARCHAR(32) NOT NULL,
    ciphertext TEXT NOT NULL,
    last4 VARCHAR(8) NOT NULL,
    validated_at TIMESTAMP,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, provider)
);

CREATE TABLE IF NOT EXISTS procurement_items (
    id VARCHAR(36) PRIMARY KEY,
    organization_id VARCHAR(36) NOT NULL REFERENCES organizations(id),
    project_id VARCHAR(36) REFERENCES projects(id),
    convention_id VARCHAR(36) REFERENCES conventions(id),
    ptba_node_id VARCHAR(36) REFERENCES ptba_nodes(id),
    code VARCHAR(64) NOT NULL,
    title VARCHAR(300) NOT NULL,
    category VARCHAR(40) NOT NULL DEFAULT 'goods',
    method VARCHAR(24) NOT NULL DEFAULT 'DC',
    estimated_amount NUMERIC(18, 2) NOT NULL DEFAULT 0,
    awarded_amount NUMERIC(18, 2),
    currency VARCHAR(8) NOT NULL DEFAULT 'XOF',
    donor_ano_required INTEGER NOT NULL DEFAULT 0,
    donor_ano_status VARCHAR(32) NOT NULL DEFAULT 'not_required',
    status VARCHAR(32) NOT NULL DEFAULT 'planned',
    target_date DATE,
    published_at DATE,
    awarded_at DATE,
    contract_ref VARCHAR(120),
    supplier_name VARCHAR(255),
    manual_ref VARCHAR(255),
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_beneficiaries_org ON beneficiaries(organization_id);
CREATE INDEX IF NOT EXISTS idx_attendance_activity ON attendance(activity_id);
CREATE INDEX IF NOT EXISTS idx_form_templates_org ON form_templates(organization_id);
CREATE INDEX IF NOT EXISTS idx_form_submissions_tpl ON form_submissions(template_id);
CREATE INDEX IF NOT EXISTS idx_report_approvals_report ON report_approvals(report_id);
CREATE INDEX IF NOT EXISTS idx_alerts_org_status ON alerts(organization_id, status);
CREATE INDEX IF NOT EXISTS idx_ai_runs_org ON ai_runs(organization_id);
CREATE INDEX IF NOT EXISTS idx_donor_deliverables_org ON donor_deliverables(organization_id);
CREATE INDEX IF NOT EXISTS idx_community_feedback_org ON community_feedback(organization_id);
CREATE INDEX IF NOT EXISTS idx_deliverable_reqs_deliv ON deliverable_requirements(deliverable_id);
CREATE INDEX IF NOT EXISTS idx_user_llm_keys_user ON user_llm_keys(user_id);
CREATE INDEX IF NOT EXISTS idx_procurement_org ON procurement_items(organization_id);
CREATE INDEX IF NOT EXISTS idx_procurement_status ON procurement_items(organization_id, status);
CREATE UNIQUE INDEX IF NOT EXISTS uq_budget_versions_one_current
    ON budget_versions(budget_id) WHERE is_current = 1;
"""


# SQLite CREATE IF NOT EXISTS does not add columns to old tables — patch gaps.
_SQLITE_COLUMN_PATCHES: dict[str, list[tuple[str, str]]] = {
    "evidences": [
        ("operation_id", "VARCHAR(36)"),
        ("storage_key", "TEXT"),
        ("duplicate_of", "VARCHAR(36)"),
        ("review_status", "VARCHAR(40) DEFAULT 'collected'"),
        ("server_received_at", "TIMESTAMP"),
    ],
    "activity_realizations": [
        ("operation_id", "VARCHAR(36)"),
        ("ptba_node_id", "VARCHAR(36)"),
        ("sync_status", "VARCHAR(40) DEFAULT 'synced'"),
        ("review_status", "VARCHAR(40) DEFAULT 'collected'"),
        ("version", "INTEGER DEFAULT 1"),
    ],
}

_USER_COLUMN_PATCHES: list[tuple[str, str]] = [
    ("first_name", "VARCHAR(128)"),
    ("last_name", "VARCHAR(128)"),
    ("address", "TEXT"),
    ("job_title", "VARCHAR(255)"),
    ("birth_year", "INTEGER"),
    ("phone", "VARCHAR(64)"),
    ("country_code", "VARCHAR(8)"),
    ("email_verified_at", "TIMESTAMP"),
]


def _existing_columns(conn, table: str) -> set[str]:  # noqa: ANN001
    url = str(engine.url)
    if url.startswith("sqlite"):
        rows = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
        return {str(r[1]) for r in rows}
    rows = conn.execute(
        text(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = current_schema() AND table_name = :t
            """
        ),
        {"t": table},
    ).fetchall()
    return {str(r[0]) for r in rows}


def _rebuild_evidences_fk_to_realizations(conn) -> None:  # noqa: ANN001
    """Legacy MVP table referenced activities(id); sync uses activity_realizations."""
    try:
        fks = conn.execute(text("PRAGMA foreign_key_list(evidences)")).fetchall()
    except Exception:
        return
    parents = {str(r[2]) for r in fks}
    if not parents or (
        "activity_realizations" in parents and "activities" not in parents
    ):
        return

    cols = _existing_columns(conn, "evidences")
    if not cols:
        return

    conn.execute(text("PRAGMA foreign_keys=OFF"))
    conn.execute(
        text(
            """
            CREATE TABLE evidences__new (
                id VARCHAR(36) PRIMARY KEY,
                activity_id VARCHAR(36) NOT NULL
                    REFERENCES activity_realizations(id),
                organization_id VARCHAR(36) NOT NULL
                    REFERENCES organizations(id),
                operation_id VARCHAR(36) NOT NULL UNIQUE,
                file_name VARCHAR(255) NOT NULL,
                mime_type VARCHAR(100) NOT NULL,
                size_bytes INTEGER NOT NULL,
                content_sha256 VARCHAR(64) NOT NULL,
                captured_at TIMESTAMP NOT NULL,
                client_created_at TIMESTAMP NOT NULL,
                device_id VARCHAR(100) NOT NULL,
                latitude DOUBLE PRECISION,
                longitude DOUBLE PRECISION,
                gps_accuracy_m DOUBLE PRECISION,
                storage_key TEXT,
                duplicate_of VARCHAR(36),
                review_status VARCHAR(40) NOT NULL DEFAULT 'collected',
                server_received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    )
    conn.execute(
        text(
            """
            INSERT INTO evidences__new (
                id, activity_id, organization_id, operation_id, file_name, mime_type,
                size_bytes, content_sha256, captured_at, client_created_at, device_id,
                latitude, longitude, gps_accuracy_m, storage_key, duplicate_of,
                review_status, server_received_at
            )
            SELECT
                e.id, e.activity_id, e.organization_id,
                COALESCE(NULLIF(e.operation_id, ''), e.id),
                e.file_name, e.mime_type, e.size_bytes, e.content_sha256,
                e.captured_at, e.client_created_at, e.device_id,
                e.latitude, e.longitude, e.gps_accuracy_m, e.storage_key,
                e.duplicate_of,
                COALESCE(e.review_status, 'collected'),
                COALESCE(e.server_received_at, CURRENT_TIMESTAMP)
            FROM evidences e
            WHERE EXISTS (
                SELECT 1 FROM activity_realizations a WHERE a.id = e.activity_id
            )
            """
        )
    )
    conn.execute(text("DROP TABLE evidences"))
    conn.execute(text("ALTER TABLE evidences__new RENAME TO evidences"))
    conn.execute(
        text(
            "CREATE INDEX IF NOT EXISTS idx_evidences_sha ON evidences(content_sha256)"
        )
    )
    conn.execute(
        text(
            "CREATE INDEX IF NOT EXISTS idx_evidences_activity ON evidences(activity_id)"
        )
    )
    conn.execute(text("PRAGMA foreign_keys=ON"))


def ensure_sqlite_schema_patches() -> None:
    """Add missing columns / fix legacy FKs on existing SQLite DBs."""
    if not str(engine.url).startswith("sqlite"):
        return
    with engine.begin() as conn:
        for table, cols in _SQLITE_COLUMN_PATCHES.items():
            try:
                existing = _existing_columns(conn, table)
            except Exception:
                continue
            if not existing:
                continue
            for name, ddl in cols:
                if name in existing:
                    continue
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
            if "operation_id" in {c[0] for c in cols}:
                existing2 = _existing_columns(conn, table)
                if "operation_id" in existing2:
                    conn.execute(
                        text(
                            f"UPDATE {table} SET operation_id = id "
                            "WHERE operation_id IS NULL OR operation_id = ''"
                        )
                    )
        _rebuild_evidences_fk_to_realizations(conn)


def ensure_user_schema_patches() -> None:
    """Portable ALTER for registration profile columns (SQLite + Postgres)."""
    with engine.begin() as conn:
        try:
            existing = _existing_columns(conn, "users")
        except Exception:
            return
        if not existing:
            return
        for name, ddl in _USER_COLUMN_PATCHES:
            if name in existing:
                continue
            conn.execute(text(f"ALTER TABLE users ADD COLUMN {name} {ddl}"))
        # Existing active accounts (e.g. legacy demo) count as verified.
        conn.execute(
            text(
                """
                UPDATE users
                SET email_verified_at = COALESCE(email_verified_at, CURRENT_TIMESTAMP)
                WHERE is_active = 1 AND email_verified_at IS NULL
                """
            )
        )


def init_db() -> None:
    with engine.begin() as conn:
        for stmt in SCHEMA_SQL.strip().split(";"):
            s = stmt.strip()
            if s:
                conn.execute(text(s))
    ensure_sqlite_schema_patches()
    ensure_user_schema_patches()


def fetch_all(sql: str, params: dict | None = None) -> list[dict]:
    with engine.connect() as conn:
        rows = conn.execute(text(sql), params or {}).mappings().all()
    return [dict(r) for r in rows]


def fetch_one(sql: str, params: dict | None = None) -> dict | None:
    with engine.connect() as conn:
        row = conn.execute(text(sql), params or {}).mappings().first()
    return dict(row) if row else None


def execute(sql: str, params: dict | None = None) -> None:
    with engine.begin() as conn:
        conn.execute(text(sql), params or {})
