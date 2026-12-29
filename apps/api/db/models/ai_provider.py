import uuid

from sqlmodel import Field

from apps.api.db.models.base import TimestampedModel

# Tasks an AI provider can be assigned to via TaskModelMapping.
AI_TASKS = ("cv_parse", "job_extract", "scoring", "email_draft", "application_questions")


class AIProviderConfig(TimestampedModel, table=True):
    __tablename__ = "ai_provider_config"

    provider: str  # anthropic | openai | ollama | ...
    encrypted_api_key: str | None = None  # nullable for Ollama
    base_url: str | None = None  # for Ollama / OpenAI-compatible endpoints
    default_model: str
    is_active: bool = Field(default=True)
    # Only one provider is ever the default at a time (enforced in the
    # router, not the DB); used as the fallback for any task with no
    # explicit TaskModelMapping.
    is_default: bool = Field(default=False)
    # Overrides the provider class's built-in capability_tier (e.g. lets a
    # user tell the app "this Ollama model is actually large/capable" so it
    # gets the full extraction prompt instead of the simplified one).
    # One of "frontier" | "standard" | "local_small", or null to use the
    # provider's own default.
    capability_tier: str | None = None


class TaskModelMapping(TimestampedModel, table=True):
    __tablename__ = "task_model_mapping"

    task: str = Field(index=True)  # one of AI_TASKS
    ai_provider_config_id: uuid.UUID = Field(foreign_key="ai_provider_config.id")
    model_override: str | None = None
