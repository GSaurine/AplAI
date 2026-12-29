"""Task -> AI provider routing.

Checks TaskModelMapping first (lets a user route, e.g., scoring to a free
local Ollama model but email drafting to Claude); then falls back to the
provider explicitly marked as default; then, as a last resort, to whichever
active provider happens to come back first, so a first-run setup with a
single provider still works with zero extra configuration.
"""

import uuid

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.ai_providers.base import AIProvider
from apps.api.ai_providers.registry import build_provider
from apps.api.db.models.ai_provider import AIProviderConfig, TaskModelMapping


class NoActiveProviderError(RuntimeError):
    pass


async def get_active_provider_config(session: AsyncSession, task: str) -> AIProviderConfig:
    mapping = (await session.exec(select(TaskModelMapping).where(TaskModelMapping.task == task))).first()
    if mapping is not None:
        config = await session.get(AIProviderConfig, mapping.ai_provider_config_id)
        if config is not None and config.is_active:
            return config

    default = (
        await session.exec(
            select(AIProviderConfig).where(AIProviderConfig.is_active == True, AIProviderConfig.is_default == True)
        )
    ).first()
    if default is not None:
        return default

    any_active = (await session.exec(select(AIProviderConfig).where(AIProviderConfig.is_active == True))).first()
    if any_active is None:
        raise NoActiveProviderError(
            "No active AI provider configured. Add one (e.g. Ollama for a free local model) in Settings."
        )
    return any_active


async def get_provider_for_task(session: AsyncSession, task: str) -> AIProvider:
    config = await get_active_provider_config(session, task)
    return build_provider(config)


async def get_provider_for_task_or_override(
    session: AsyncSession, task: str, override_provider_id: uuid.UUID | None
) -> AIProvider:
    """Same as get_provider_for_task, but lets a single call explicitly pick
    one of the user's configured providers instead of using the task's
    routed/default one -- e.g. "write this cover letter with Claude even
    though Ollama is my default for drafting"."""
    if override_provider_id is None:
        return await get_provider_for_task(session, task)

    config = await session.get(AIProviderConfig, override_provider_id)
    if config is None or not config.is_active:
        raise NoActiveProviderError("That AI provider isn't configured or is disabled anymore.")
    return build_provider(config)
