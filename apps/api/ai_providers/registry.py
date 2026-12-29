"""Provider registry: the plugin surface for adding a new AI backend.

To add a provider: implement `AIProvider` in a new module, then add one line
here mapping its `provider` key to the class. `build_provider` handles
turning a stored `AIProviderConfig` row into a ready-to-use instance.
"""

from apps.api.ai_providers.anthropic_provider import AnthropicProvider
from apps.api.ai_providers.base import AIProvider
from apps.api.ai_providers.google_provider import GoogleProvider
from apps.api.ai_providers.ollama_provider import OllamaProvider
from apps.api.ai_providers.openai_provider import OpenAIProvider
from apps.api.db.models.ai_provider import AIProviderConfig
from apps.api.services import crypto

PROVIDERS: dict[str, type[AIProvider]] = {
    "ollama": OllamaProvider,
    "anthropic": AnthropicProvider,
    "openai": OpenAIProvider,
    "google": GoogleProvider,
}


def build_provider(config: AIProviderConfig) -> AIProvider:
    provider_cls = PROVIDERS.get(config.provider)
    if provider_cls is None:
        raise ValueError(f"Unknown AI provider '{config.provider}'. Registered: {list(PROVIDERS)}")

    if config.provider == "ollama":
        provider = OllamaProvider(base_url=config.base_url or "http://localhost:11434", model=config.default_model)
    else:
        if not config.encrypted_api_key:
            raise ValueError(f"AI provider '{config.provider}' requires an API key.")
        api_key = crypto.decrypt(config.encrypted_api_key)

        if config.provider == "anthropic":
            provider = AnthropicProvider(api_key=api_key, model=config.default_model)
        elif config.provider == "google":
            provider = GoogleProvider(api_key=api_key, model=config.default_model)
        else:
            provider = OpenAIProvider(api_key=api_key, model=config.default_model, base_url=config.base_url)

    if config.capability_tier:
        # User-declared override (e.g. "this Ollama model is actually
        # large/capable") -- takes priority over the class's own default,
        # which picks which prompt/parse path (rich JSON vs. simplified) gets used.
        provider.capability_tier = config.capability_tier

    return provider
