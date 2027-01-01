"""Application settings. Imported by db.py and main.py.

Caller: db.py engine, main.py lifespan, security.py JWT, auth router.
Existing file overwrite — sole Settings module. Reads .env keys:
DATABASE_URL, JWT_SECRET, APP_ENV, DEMO_ADMIN_*, BOOTSTRAP_DEMO_ADMIN.
User: « on a installer des agent claude icic… si les agents cursor echoe »
+ plan Agents IA (P0 secrets hors prod).
"""

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET = "fieldproof-dev-only-change-me"
DEFAULT_DEMO_PASSWORD = "demo-admin-change-me"


class Settings(BaseSettings):
    database_url: str = "sqlite:///./fieldproof_mvp.db"
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5174,http://127.0.0.1:5174"
    )
    app_name: str = "FieldProof AI API"
    app_version: str = "0.9.0"
    app_env: str = "dev"  # dev | test | demo | prod
    jwt_secret: str = DEFAULT_JWT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 720
    jwt_issuer: str = "fieldproof-ai"
    jwt_audience: str = "fieldproof-api"
    trusted_hosts: str = "localhost,127.0.0.1,testserver"
    demo_admin_email: str = "admin@demo.fieldproof.local"
    demo_admin_password: str = DEFAULT_DEMO_PASSWORD
    bootstrap_demo_admin: bool = True
    seed_demo_on_boot: bool = False  # demo public : peupler IFRIZ au 1er démarrage
    storage_root: str = "./storage"
    login_rate_limit_per_min: int = 20
    # Email transports (Render blocks outbound SMTP → prefer webhook/Resend)
    email_user: str = ""
    email_pass: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    email_from_name: str = "FieldProof AI"
    email_otp_ttl_minutes: int = 15
    email_webhook_url: str = ""  # Google Apps Script / HTTPS relay
    email_webhook_secret: str = ""
    resend_api_key: str = ""
    resend_from: str = "FieldProof AI <onboarding@resend.dev>"
    # Supabase Auth OTP (HTTPS — works on Render free when SMTP is blocked)
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    # Where Supabase magic-link / signup redirects land (must match Site URL allow-list)
    frontend_public_url: str = "http://127.0.0.1:5173"
    # Demo/server LLM fallbacks (BYOK user keys still win). Never commit real values.
    gemini_api_key: str = ""
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    freellm_api_key: str = ""
    freellm_base_url: str = "http://127.0.0.1:31415/v1"
    freellm_model: str = "auto"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
is_sqlite = settings.database_url.startswith("sqlite")


def reload_settings() -> Settings:
    """Re-read env (needed when pytest modules set DATABASE_URL after first import).

    Mutates the existing Settings instance in place so modules that did
    `from app.config import settings` keep seeing current values.
    """
    global is_sqlite
    fresh = Settings()
    for key, value in fresh.__dict__.items():
        object.__setattr__(settings, key, value)
    is_sqlite = settings.database_url.startswith("sqlite")
    return settings


def assert_secure_runtime() -> None:
    """Refuse known defaults outside explicit dev/test.

    `demo` = sandbox public gratuit (recruteurs) : bootstrap admin autorisé,
    mais JWT et mot de passe ne doivent pas rester les valeurs par défaut.
    """
    env = (settings.app_env or "dev").lower()
    if env in ("dev", "test"):
        return
    if settings.jwt_secret == DEFAULT_JWT_SECRET or len(settings.jwt_secret) < 32:
        raise RuntimeError(
            "JWT_SECRET must be a strong unique secret (≥32 chars) outside dev/test"
        )
    if (
        settings.bootstrap_demo_admin
        and settings.demo_admin_password == DEFAULT_DEMO_PASSWORD
    ):
        raise RuntimeError("DEMO_ADMIN_PASSWORD must be changed outside dev/test")
    if env == "prod" and settings.bootstrap_demo_admin:
        raise RuntimeError("BOOTSTRAP_DEMO_ADMIN must be false in prod")
    has_smtp = bool(settings.email_user and settings.email_pass)
    has_webhook = bool((settings.email_webhook_url or "").strip())
    has_resend = bool((settings.resend_api_key or "").strip())
    has_supabase = bool(
        (settings.supabase_url or "").strip()
        and (settings.supabase_service_role_key or "").strip()
    )
    if env not in ("dev", "test") and not (
        has_smtp or has_webhook or has_resend or has_supabase
    ):
        raise RuntimeError(
            "Email transport required outside dev/test "
            "(SUPABASE_*, EMAIL_WEBHOOK_URL, RESEND_API_KEY, or EMAIL_USER/PASS)"
        )
    if "*" in settings.cors_origins:
        raise RuntimeError("CORS_ORIGINS must not use wildcard in production")
    if settings.jwt_expire_minutes > 1440:
        raise RuntimeError("JWT_EXPIRE_MINUTES too long for production (>24h)")
