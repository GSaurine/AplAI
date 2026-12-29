import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.ai_providers.discovery import ModelDiscoveryError, discover_models
from apps.api.ai_providers.registry import PROVIDERS, build_provider
from apps.api.db.models.ai_provider import AIProviderConfig, TaskModelMapping
from apps.api.db.session import get_session
from apps.api.schemas.ai_provider import (
    AIProviderConfigCreate,
    AIProviderConfigRead,
    DiscoverModelsRequest,
    DiscoverModelsResponse,
)
from apps.api.services import crypto

router = APIRouter(prefix="/api/ai-providers", tags=["ai-providers"])


def _mask(key: str) -> str:
    if len(key) <= 8:
        return "*" * len(key)
    return f"{key[:3]}...{key[-4:]}"


def _to_read(config: AIProviderConfig) -> AIProviderConfigRead:
    preview = _mask(crypto.decrypt(config.encrypted_api_key)) if config.encrypted_api_key else None
    return AIProviderConfigRead(
        id=config.id,
        provider=config.provider,
        api_key_preview=preview,
        base_url=config.base_url,
        default_model=config.default_model,
        is_active=config.is_active,
        is_default=config.is_default,
        capability_tier=config.capability_tier,
    )


@router.get("", response_model=list[AIProviderConfigRead])
async def list_providers(session: AsyncSession = Depends(get_session)):
    configs = (await session.exec(select(AIProviderConfig))).all()
    return [_to_read(c) for c in configs]


@router.post("", response_model=AIProviderConfigRead, status_code=201)
async def create_provider(payload: AIProviderConfigCreate, session: AsyncSession = Depends(get_session)):
    if payload.provider not in PROVIDERS:
        raise HTTPException(400, f"Unknown provider '{payload.provider}'. Options: {list(PROVIDERS)}")
    if payload.provider != "ollama" and not payload.api_key:
        raise HTTPException(400, f"Provider '{payload.provider}' requires an API key.")

    is_first_provider = (await session.exec(select(AIProviderConfig))).first() is None

    config = AIProviderConfig(
        provider=payload.provider,
        encrypted_api_key=crypto.encrypt(payload.api_key) if payload.api_key else None,
        base_url=payload.base_url,
        default_model=payload.default_model,
        is_active=payload.is_active,
        capability_tier=payload.capability_tier,
        # The first provider ever added just works with zero extra clicks;
        # anything added after that is opt-in via "Set as default".
        is_default=is_first_provider,
    )
    session.add(config)
    await session.commit()
    await session.refresh(config)
    return _to_read(config)


@router.post("/{provider_id}/set-default", response_model=AIProviderConfigRead)
async def set_default_provider(provider_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    config = await session.get(AIProviderConfig, provider_id)
    if config is None:
        raise HTTPException(404, "AI provider config not found")

    others = (await session.exec(select(AIProviderConfig).where(AIProviderConfig.id != provider_id))).all()
    for other in others:
        if other.is_default:
            other.is_default = False
            session.add(other)

    config.is_default = True
    session.add(config)
    await session.commit()
    await session.refresh(config)
    return _to_read(config)


@router.post("/discover-models", response_model=DiscoverModelsResponse)
async def discover_provider_models(payload: DiscoverModelsRequest):
    """Live connection test: lists models actually available to this
    provider/key right now, rather than relying on a hardcoded catalog that
    inevitably goes stale as providers ship new models."""
    if payload.provider not in PROVIDERS:
        raise HTTPException(400, f"Unknown provider '{payload.provider}'. Options: {list(PROVIDERS)}")
    try:
        models = await discover_models(payload.provider, payload.api_key, payload.base_url)
    except ModelDiscoveryError as exc:
        raise HTTPException(400, str(exc)) from exc
    return DiscoverModelsResponse(models=models)


@router.delete("/{provider_id}", status_code=204)
async def delete_provider(provider_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    config = await session.get(AIProviderConfig, provider_id)
    if config is None:
        raise HTTPException(404, "AI provider config not found")
    was_default = config.is_default

    mappings = (
        await session.exec(select(TaskModelMapping).where(TaskModelMapping.ai_provider_config_id == provider_id))
    ).all()
    for mapping in mappings:
        await session.delete(mapping)

    await session.delete(config)
    await session.flush()

    if was_default:
        replacement = (await session.exec(select(AIProviderConfig))).first()
        if replacement is not None:
            replacement.is_default = True
            session.add(replacement)

    await session.commit()


@router.post("/{provider_id}/health", response_model=dict)
async def check_provider_health(provider_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    config = await session.get(AIProviderConfig, provider_id)
    if config is None:
        raise HTTPException(404, "AI provider config not found")
    provider = build_provider(config)
    return {"healthy": await provider.health_check()}
