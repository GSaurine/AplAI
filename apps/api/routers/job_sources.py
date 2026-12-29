import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.db.models.job_source import JobSourceConfig
from apps.api.db.session import get_session
from apps.api.schemas.job_source import JobSourceConfigCreate, JobSourceConfigRead
from apps.api.services import crypto

router = APIRouter(prefix="/api/job-sources", tags=["job-sources"])


def _mask(key: str) -> str:
    if len(key) <= 8:
        return "*" * len(key)
    return f"{key[:3]}...{key[-4:]}"


def _to_read(config: JobSourceConfig) -> JobSourceConfigRead:
    preview = _mask(crypto.decrypt(config.encrypted_app_key)) if config.encrypted_app_key else None
    return JobSourceConfigRead(
        id=config.id,
        source=config.source,
        app_id=config.app_id,
        app_key_preview=preview,
        default_country=config.default_country,
        is_active=config.is_active,
    )


@router.get("/config", response_model=list[JobSourceConfigRead])
async def list_job_source_configs(session: AsyncSession = Depends(get_session)):
    configs = (await session.exec(select(JobSourceConfig))).all()
    return [_to_read(c) for c in configs]


@router.post("/config", response_model=JobSourceConfigRead, status_code=201)
async def upsert_job_source_config(payload: JobSourceConfigCreate, session: AsyncSession = Depends(get_session)):
    existing = (
        await session.exec(select(JobSourceConfig).where(JobSourceConfig.source == payload.source))
    ).first()

    encrypted_app_key = crypto.encrypt(payload.app_key) if payload.app_key else None
    if existing is not None:
        existing.app_id = payload.app_id
        if encrypted_app_key is not None:
            existing.encrypted_app_key = encrypted_app_key
        existing.default_country = payload.default_country
        existing.is_active = payload.is_active
        session.add(existing)
        await session.commit()
        await session.refresh(existing)
        return _to_read(existing)

    config = JobSourceConfig(
        source=payload.source,
        app_id=payload.app_id,
        encrypted_app_key=encrypted_app_key,
        default_country=payload.default_country,
        is_active=payload.is_active,
    )
    session.add(config)
    await session.commit()
    await session.refresh(config)
    return _to_read(config)


@router.delete("/config/{config_id}", status_code=204)
async def delete_job_source_config(config_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    config = await session.get(JobSourceConfig, config_id)
    if config is None:
        raise HTTPException(404, "Job source config not found")
    await session.delete(config)
    await session.commit()
