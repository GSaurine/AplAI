import uuid
from typing import Literal

from pydantic import BaseModel

CapabilityTierOverride = Literal["frontier", "standard", "local_small"]


class AIProviderConfigCreate(BaseModel):
    provider: str  # ollama | anthropic | openai | google
    api_key: str | None = None  # plaintext in the request only; encrypted before storage
    base_url: str | None = None
    default_model: str
    is_active: bool = True
    # Lets a user tell the app "this Ollama model is actually large/capable"
    # so it skips the simplified extraction prompt. Null = use the
    # provider's own default (frontier for hosted APIs, local_small for Ollama).
    capability_tier: CapabilityTierOverride | None = None


class AIProviderConfigRead(BaseModel):
    id: uuid.UUID
    provider: str
    api_key_preview: str | None = None
    base_url: str | None = None
    default_model: str
    is_active: bool
    is_default: bool
    capability_tier: str | None = None


class TaskModelMappingCreate(BaseModel):
    task: str
    ai_provider_config_id: uuid.UUID
    model_override: str | None = None


class DiscoverModelsRequest(BaseModel):
    provider: str  # ollama | anthropic | openai | google
    api_key: str | None = None
    base_url: str | None = None


class DiscoverModelsResponse(BaseModel):
    models: list[str]
