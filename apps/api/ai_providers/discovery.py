"""Live "what models can I actually use" discovery, keyed by provider.

Deliberately kept separate from the AIProvider ABC (base.py): this is a
setup-time convenience for the Settings UI (populate a model dropdown /
"test connection" before saving a provider config), not part of the
score/draft/parse/extract pipeline contract every adapter implements.

We fetch live from each provider's own models-list API rather than
hardcoding a model catalog, since model line-ups change over time and a
stale hardcoded list would silently break as an id gets renamed or retired.
"""


import httpx
from anthropic import AsyncAnthropic
from google import genai
from openai import AsyncOpenAI


class ModelDiscoveryError(RuntimeError):
    pass


async def list_ollama_models(base_url: str) -> list[str]:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{base_url.rstrip('/')}/api/tags")
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise ModelDiscoveryError(f"Could not reach Ollama at {base_url}: {exc}") from exc

    return sorted(m["name"] for m in response.json().get("models", []))


async def list_anthropic_models(api_key: str) -> list[str]:
    try:
        client = AsyncAnthropic(api_key=api_key)
        return sorted([m.id async for m in client.models.list()])
    except Exception as exc:
        raise ModelDiscoveryError(f"Could not list Anthropic models: {exc}") from exc


async def list_openai_models(api_key: str, base_url: str | None = None) -> list[str]:
    try:
        client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        response = await client.models.list()
        return sorted(m.id for m in response.data)
    except Exception as exc:
        raise ModelDiscoveryError(f"Could not list OpenAI models: {exc}") from exc


async def list_google_models(api_key: str) -> list[str]:
    try:
        client = genai.Client(api_key=api_key)
        names = []
        async for m in await client.aio.models.list():
            name = m.name or ""
            names.append(name.removeprefix("models/"))
        return sorted(names)
    except Exception as exc:
        raise ModelDiscoveryError(f"Could not list Google models: {exc}") from exc


async def discover_models(provider: str, api_key: str | None, base_url: str | None) -> list[str]:
    if provider == "ollama":
        return await list_ollama_models(base_url or "http://localhost:11434")
    if not api_key:
        raise ModelDiscoveryError(f"Provider '{provider}' requires an API key to list models.")
    if provider == "anthropic":
        return await list_anthropic_models(api_key)
    if provider == "openai":
        return await list_openai_models(api_key, base_url)
    if provider == "google":
        return await list_google_models(api_key)
    raise ModelDiscoveryError(f"Unknown provider '{provider}'.")
