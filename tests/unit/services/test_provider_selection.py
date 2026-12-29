import pytest

from apps.api.db.models.ai_provider import AIProviderConfig
from apps.api.services.pipeline.provider_selection import (
    NoActiveProviderError,
    get_active_provider_config,
    get_provider_for_task_or_override,
)


async def test_prefers_the_default_provider_over_arbitrary_ordering(session):
    first = AIProviderConfig(provider="ollama", default_model="llama3.1", is_active=True, is_default=False)
    second = AIProviderConfig(provider="google", default_model="gemini-2.0-flash", is_active=True, is_default=True)
    session.add(first)
    session.add(second)
    await session.commit()

    config = await get_active_provider_config(session, "cv_parse")
    assert config.id == second.id


async def test_falls_back_to_any_active_provider_when_none_is_default(session):
    only = AIProviderConfig(provider="ollama", default_model="llama3.1", is_active=True, is_default=False)
    session.add(only)
    await session.commit()

    config = await get_active_provider_config(session, "cv_parse")
    assert config.id == only.id


async def test_override_picks_the_explicitly_requested_provider_over_the_default(session):
    default = AIProviderConfig(provider="ollama", default_model="llama3.1", is_active=True, is_default=True)
    other = AIProviderConfig(provider="ollama", default_model="mistral", is_active=True, is_default=False)
    session.add(default)
    session.add(other)
    await session.commit()

    provider = await get_provider_for_task_or_override(session, "email_draft", other.id)
    assert provider.model == "mistral"


async def test_override_falls_back_to_routed_provider_when_none_given(session):
    default = AIProviderConfig(provider="ollama", default_model="llama3.1", is_active=True, is_default=True)
    session.add(default)
    await session.commit()

    provider = await get_provider_for_task_or_override(session, "email_draft", None)
    assert provider.model == "llama3.1"


async def test_override_rejects_an_inactive_provider(session):
    inactive = AIProviderConfig(provider="ollama", default_model="llama3.1", is_active=False, is_default=False)
    session.add(inactive)
    await session.commit()

    with pytest.raises(NoActiveProviderError):
        await get_provider_for_task_or_override(session, "email_draft", inactive.id)


async def test_override_rejects_an_unknown_provider_id(session):
    import uuid

    with pytest.raises(NoActiveProviderError):
        await get_provider_for_task_or_override(session, "email_draft", uuid.uuid4())
