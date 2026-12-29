import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.db.models.job import JobListing
from apps.api.db.session import get_session
from apps.api.job_sources.base import JobSearchQuery
from apps.api.job_sources.dedupe import compute_dedupe_hash
from apps.api.job_sources.manual_paste import ingest_manual_job
from apps.api.schemas.job import (
    ConnectorErrorRead,
    JobListingRead,
    JobPasteRequest,
    JobSearchRequest,
    JobSearchResponse,
)
from apps.api.services.pipeline.discover import discover_jobs
from apps.api.services.pipeline.provider_selection import (
    NoActiveProviderError,
    get_provider_for_task,
)

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("/search", response_model=JobSearchResponse)
async def search_jobs(payload: JobSearchRequest, session: AsyncSession = Depends(get_session)):
    query = JobSearchQuery(
        keywords=payload.keywords, location=payload.location, remote_only=payload.remote_only, country=payload.country
    )
    jobs, errors = await discover_jobs(session, query)
    return JobSearchResponse(
        jobs=[JobListingRead.model_validate(job, from_attributes=True) for job in jobs],
        errors=[ConnectorErrorRead(source=e.source, message=str(e)) for e in errors],
    )


@router.post("/paste", response_model=JobListingRead)
async def paste_job(payload: JobPasteRequest, response: Response, session: AsyncSession = Depends(get_session)):
    try:
        provider = await get_provider_for_task(session, "job_extract")
    except NoActiveProviderError as exc:
        raise HTTPException(400, str(exc)) from exc

    try:
        normalized = await ingest_manual_job(payload.text_or_url, provider)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    dedupe_hash = compute_dedupe_hash(normalized.title, normalized.company, normalized.url)

    existing = (await session.exec(select(JobListing).where(JobListing.dedupe_hash == dedupe_hash))).first()
    if existing is not None:
        response.status_code = 200
        return existing

    job = JobListing(**normalized.model_dump(), dedupe_hash=dedupe_hash)
    session.add(job)
    await session.commit()
    await session.refresh(job)
    response.status_code = 201
    return job


@router.get("", response_model=list[JobListingRead])
async def list_jobs(session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(JobListing).order_by(JobListing.discovered_at.desc()))
    return result.all()


@router.get("/{job_id}", response_model=JobListingRead)
async def get_job(job_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    job = await session.get(JobListing, job_id)
    if job is None:
        raise HTTPException(404, "Job listing not found")
    return job
