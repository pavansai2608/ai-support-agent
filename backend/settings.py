"""All configuration comes from environment variables (or .env for local runs)."""

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    log_level: str = "INFO"
    # Comma separated list of browser origins that may call the API.
    cors_origins: str = ""

    postgres_host: str
    postgres_port: int
    postgres_user: str
    postgres_password: SecretStr
    postgres_db: str

    qdrant_url: str
    # For searches and uploads. Health checks use the shorter dependency timeout.
    qdrant_timeout_seconds: int = 20

    dependency_timeout_seconds: float = 3.0

    # Embeddings and search
    embedding_model_dir: str = "models_cache/e5-small"
    qdrant_collection: str = "documents"
    retrieval_top_k: int = 4
    # Chosen with evals/tune_cutoff.py on the dev set.
    retrieval_min_score: float = 0.72

    # LLM providers, tried in this order
    llm_providers: str = "groq,gemini"
    groq_api_key: SecretStr = SecretStr("")
    gemini_api_key: SecretStr = SecretStr("")
    groq_model: str = "openai/gpt-oss-120b"
    # A second Groq model: Groq counts the daily limit per model. Empty turns it off.
    groq_backup_model: str = "qwen/qwen3.8-27b"
    gemini_model: str = "gemini-3.5-flash-lite"
    # Tried after gemini_model: its free daily limit is counted separately. Empty turns it off.
    gemini_backup_model: str = "gemini-3.1-flash-lite"
    llm_timeout_seconds: float = 20.0
    llm_max_retries: int = 1
    llm_max_tokens: int = 900
    # The smaller model that only routes messages.
    groq_router_model: str = "openai/gpt-oss-20b"

    # Agent
    agent_step_limit: int = 8
    agent_timeout_seconds: float = 45.0
    history_messages: int = 6

    # Booking
    business_timezone: str = "Asia/Kolkata"
    booking_days_ahead: int = 14
    booking_draft_minutes: int = 30

    # Integrations. Each one is off until its keys are set.
    google_service_account_file: str = ""
    google_calendar_id: str = ""  # used by the live calendar test
    razorpay_key_id: str = ""
    razorpay_key_secret: SecretStr = SecretStr("")
    razorpay_webhook_secret: SecretStr = SecretStr("")
    # Local testing only: invent payment links that do not work.
    fake_payments: bool = False
    # How often to ask Razorpay about unpaid links, and how long after booking to go on asking.
    # Razorpay's webhook is faster but may not arrive. 0 seconds turns the check off.
    payment_check_seconds: int = Field(default=60, ge=0)
    payment_check_hours: int = Field(default=72, ge=1)
    integration_timeout_seconds: float = 10.0
    # Off by default, because Meta restricts accounts of unverified businesses. A token alone does
    # not turn it on.
    whatsapp_enabled: bool = False
    whatsapp_access_token: SecretStr = SecretStr("")
    whatsapp_app_secret: SecretStr = SecretStr("")  # signs incoming webhooks
    whatsapp_verify_token: SecretStr = SecretStr("")  # typed into Meta when adding the webhook
    whatsapp_phone_number_id: str = ""  # used by the live test
    whatsapp_test_recipient: str = ""  # used by the live test
    # Local testing only: log replies instead of sending them.
    fake_whatsapp: bool = False
    # Tracing is on when a key is set.
    langsmith_api_key: SecretStr = SecretStr("")
    langsmith_project: str = "support-agent"
    langsmith_api_url: str = ""  # leave empty for the default region
    vapi_webhook_secret: SecretStr = SecretStr("")  # Vapi sends it on every request

    # Limits
    max_upload_mb: int = 10
    max_pdf_pages: int = 200
    max_web_page_kb: int = 2048
    web_fetch_timeout_seconds: float = 15.0
    rate_limit_per_minute: int = 30
    # All visitors of one business's chat widget together.
    widget_rate_limit_per_minute: int = 120
    staff_session_hours: int = 12

    @field_validator("cors_origins")
    @classmethod
    def reject_wildcard(cls, value: str) -> str:
        if "*" in value:
            raise ValueError("CORS_ORIGINS must list exact origins, '*' is not allowed")
        return value

    @field_validator("razorpay_key_id")
    @classmethod
    def test_keys_only(cls, value: str) -> str:
        if value and not value.startswith("rzp_test_"):
            raise ValueError("only Razorpay test keys (rzp_test_...) are supported")
        return value

    @field_validator("llm_providers")
    @classmethod
    def known_providers(cls, value: str) -> str:
        names = [name.strip() for name in value.split(",") if name.strip()]
        if not names or any(name not in ("groq", "gemini") for name in names):
            raise ValueError("LLM_PROVIDERS must list 'groq' and/or 'gemini'")
        return ",".join(names)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
