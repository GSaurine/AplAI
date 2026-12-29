import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.db.models.application import Application, ApplicationEvent
from apps.api.db.models.base import utcnow
from apps.api.db.session import get_session
from apps.api.schemas.application import (
    ApplicationCreate,
    ApplicationEventRead,
    ApplicationQuestionsResponse,
    ApplicationRead,
    DraftCoverLetterRequest,
    EmailDraftRead,
    ScoreResultRead,
)
from apps.api.services.pipeline.application_questions import get_application_question_help
from apps.api.services.pipeline.draft import draft_cover_letter
from apps.api.services.pipeline.provider_selection import (
    NoActiveProviderError,
    get_provider_for_task,
    get_provider_for_task_or_override,
)
from apps.api.services.pipeline.score import score_application

# Statuses from which "mark as applied" makes sense -- once an application
# has actually been sent/responded to, re-marking it as applied is a no-op.
_APPLIABLE_STATUSES = {"discovered", "queued_review", "scored", "drafted", "pending_send"}

router = APIRouter(prefix="/api/applications", tags=["applications"])


@router.post("", response_model=ApplicationRead, status_code=201)
async def create_application(payload: ApplicationCreate, session: AsyncSession = Depends(get_session)):
    application = Application(
        job_listing_id=payload.job_listing_id, user_profile_id=payload.user_profile_id, mode=payload.mode
    )
    session.add(application)
    await session.flush()
    session.add(
        ApplicationEvent(
            application_id=application.id, from_status=None, to_status="discovered", actor="user"
        )
    )
    await session.commit()
    await session.refresh(application)
    return application


@router.get("", response_model=list[ApplicationRead])
async def list_applications(session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(Application))
    return result.all()


@router.get("/{application_id}", response_model=ApplicationRead)
async def get_application(application_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    application = await session.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")
    return application


@router.get("/{application_id}/events", response_model=list[ApplicationEventRead])
async def list_application_events(application_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    result = await session.exec(
        select(ApplicationEvent)
        .where(ApplicationEvent.application_id == application_id)
        .order_by(ApplicationEvent.created_at)
    )
    return result.all()


@router.post("/{application_id}/score", response_model=ScoreResultRead)
async def score(application_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    application = await session.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")
    try:
        provider = await get_provider_for_task(session, "scoring")
    except NoActiveProviderError as exc:
        raise HTTPException(400, str(exc)) from exc

    return await score_application(session, application, provider)


@router.post("/{application_id}/draft-cover-letter", response_model=EmailDraftRead)
async def draft_cover_letter_endpoint(
    application_id: uuid.UUID,
    payload: DraftCoverLetterRequest | None = None,
    session: AsyncSession = Depends(get_session),
):
    application = await session.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")
    try:
        provider = await get_provider_for_task_or_override(
            session, "email_draft", payload.ai_provider_id if payload else None
        )
    except NoActiveProviderError as exc:
        raise HTTPException(400, str(exc)) from exc

    return await draft_cover_letter(session, application, provider)


@router.post("/{application_id}/application-questions", response_model=ApplicationQuestionsResponse)
async def application_questions(application_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    """Preview only: fetches the job's real application-form questions (when
    it's Greenhouse-hosted -- see docs/job-source-guide.md) and returns
    AI-suggested answers grounded in the profile. Never persisted, never
    submitted -- purely for the user to review before applying themselves."""
    application = await session.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")
    try:
        provider = await get_provider_for_task(session, "application_questions")
    except NoActiveProviderError as exc:
        raise HTTPException(400, str(exc)) from exc

    return await get_application_question_help(session, application, provider)


@router.post("/{application_id}/mark-applied", response_model=ApplicationRead)
async def mark_applied(application_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    """Call this after the user has actually submitted the application on
    the real job site -- there's no API-based auto-submit for arbitrary
    listings (Greenhouse/Lever's apply endpoints require a per-employer key
    only the employer can issue), so this is how a manually-completed
    application gets reflected in the tracker."""
    application = await session.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")

    if application.status in _APPLIABLE_STATUSES:
        previous_status = application.status
        application.status = "sent"
        application.last_status_change_at = utcnow().isoformat()
        application.applied_at = utcnow().isoformat()
        session.add(application)
        session.add(
            ApplicationEvent(
                application_id=application.id,
                from_status=previous_status,
                to_status="sent",
                actor="user",
                note="Marked as applied by user",
            )
        )
        await session.commit()
        await session.refresh(application)

    return application
