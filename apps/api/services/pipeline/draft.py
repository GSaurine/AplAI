from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.ai_providers.base import AIProvider, JobContext
from apps.api.db.models.application import Application, ApplicationEvent
from apps.api.db.models.base import utcnow
from apps.api.db.models.email import EmailDraft
from apps.api.db.models.job import JobListing
from apps.api.db.models.profile import UserProfile
from apps.api.services.pipeline.context import build_profile_context

# Statuses from which drafting a cover letter is allowed to advance the
# application forward. Regenerating a letter for an application that's
# already further along (e.g. "sent") must not regress its status.
_ADVANCEABLE_STATUSES = {"discovered", "queued_review", "scored"}


async def draft_cover_letter(session: AsyncSession, application: Application, provider: AIProvider) -> EmailDraft:
    profile = await session.get(UserProfile, application.user_profile_id)
    job = await session.get(JobListing, application.job_listing_id)
    if profile is None or job is None:
        raise ValueError("Application references a missing profile or job listing.")

    result_dto = await provider.draft_email(
        build_profile_context(profile),
        JobContext(
            title=job.title, company=job.company, location=job.location, description_text=job.description_text
        ),
        contact=None,
    )

    draft = EmailDraft(
        application_id=application.id,
        subject=result_dto.subject,
        body_text=result_dto.body_text,
        provider=provider.name,
        model_name=getattr(provider, "model", provider.name),
    )
    session.add(draft)

    if application.status in _ADVANCEABLE_STATUSES:
        previous_status = application.status
        application.status = "drafted"
        application.last_status_change_at = utcnow().isoformat()
        session.add(application)
        session.add(
            ApplicationEvent(
                application_id=application.id,
                from_status=previous_status,
                to_status="drafted",
                actor="scheduler" if application.mode == "full_auto" else "user",
                note=f"Cover letter drafted by {provider.name}",
            )
        )

    await session.commit()
    await session.refresh(draft)
    return draft
