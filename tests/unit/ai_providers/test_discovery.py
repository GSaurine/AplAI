import pytest

from apps.api.ai_providers.discovery import ModelDiscoveryError, discover_models


@pytest.mark.parametrize("provider", ["anthropic", "openai", "google"])
async def test_discover_models_requires_api_key(provider):
    with pytest.raises(ModelDiscoveryError, match="requires an API key"):
        await discover_models(provider, api_key=None, base_url=None)


async def test_discover_models_rejects_unknown_provider():
    with pytest.raises(ModelDiscoveryError, match="Unknown provider"):
        await discover_models("bogus", api_key="key", base_url=None)


async def test_discover_models_ollama_unreachable_raises_clear_error():
    with pytest.raises(ModelDiscoveryError, match="Could not reach Ollama"):
        await discover_models("ollama", api_key=None, base_url="http://127.0.0.1:1")
