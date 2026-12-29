from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.ai_providers.base import AIProvider, JobContext
from apps.api.db.models.application import Application, ApplicationEvent
from apps.api.db.models.base import utcnow
from apps.api.db.models.job import JobListing
from apps.api.db.models.profile import UserProfile
from apps.api.db.models.score import ScoreResult
from apps.api.services.pipeline.context import build_profile_context


async def score_application(session: AsyncSession, application: Application, provider: AIProvider) -> ScoreResult:
    profile = await session.get(UserProfile, application.user_profile_id)
    job = await session.get(JobListing, application.job_listing_id)
    if profile is None or job is None:
        raise ValueError("Application references a missing profile or job listing.")

    result_dto = await provider.score_job_fit(
        build_profile_context(profile),
        JobContext(title=job.title, company=job.company, location=job.location, description_text=job.description_text),
    )

    score = ScoreResult(
        application_id=application.id,
        job_listing_id=job.id,
        provider=provider.name,
        model_name=getattr(provider, "model", provider.name),
        fit_score=result_dto.fit_score,
        rationale_text=result_dto.rationale_text,
        matched_skills=result_dto.matched_skills,
        missing_skills=result_dto.missing_skills,
        parse_degraded=result_dto.parse_degraded,
    )
    session.add(score)

    previous_status = application.status
    application.status = "scored"
    application.last_status_change_at = utcnow().isoformat()
    session.add(application)
    session.add(
        ApplicationEvent(
            application_id=application.id,
            from_status=previous_status,
            to_status="scored",
            actor="scheduler" if application.mode == "full_auto" else "user",
            note=f"Scored by {provider.name} (fit={score.fit_score})",
        )
    )

    await session.commit()
    await session.refresh(score)
    return score
