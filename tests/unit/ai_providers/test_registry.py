import uuid
from datetime import UTC, datetime

from apps.api.ai_providers.registry import PROVIDERS, build_provider
from apps.api.db.models.ai_provider import AIProviderConfig


def test_all_four_providers_registered():
    assert set(PROVIDERS) == {"ollama", "anthropic", "openai", "google"}


def _make_config(**overrides) -> AIProviderConfig:
    now = datetime.now(UTC)
    defaults = {
        "id": uuid.uuid4(),
        "created_at": now,
        "updated_at": now,
        "provider": "ollama",
        "encrypted_api_key": None,
        "base_url": None,
        "default_model": "llama3.1",
        "is_active": True,
        "is_default": False,
        "capability_tier": None,
    }
    defaults.update(overrides)
    return AIProviderConfig(**defaults)


def test_ollama_defaults_to_local_small_tier():
    provider = build_provider(_make_config())
    assert provider.capability_tier == "local_small"


def test_capability_tier_override_replaces_provider_default():
    provider = build_provider(_make_config(capability_tier="frontier"))
    assert provider.capability_tier == "frontier"
