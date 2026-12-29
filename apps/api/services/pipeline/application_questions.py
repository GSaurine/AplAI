"""Preview-only "application help": fetches an ATS-hosted job's real
application-form questions and asks the AI to suggest answers grounded in
the candidate's profile. Nothing here is persisted or submitted anywhere --
the user reviews the suggestions and pastes into the real form themselves.
See docs/job-source-guide.md for why there's no auto-submit.
"""

from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.ai_providers.base import AIProvider, JobContext
from apps.api.db.models.application import Application
from apps.api.db.models.job import JobListing
from apps.api.db.models.profile import UserProfile
from apps.api.job_sources.ats_detect import detect_ats
from apps.api.job_sources.greenhouse import GreenhouseConnectionError, fetch_application_questions
from apps.api.schemas.application import ApplicationQuestionAnswer, ApplicationQuestionsResponse
from apps.api.services.pipeline.context import build_profile_context

_LEVER_NOTE = (
    "This job is hosted on Lever. Lever's public API no longer allows reading application "
    "questions (it now requires an employer-issued key we don't have), so we can't help "
    "pre-fill this one -- use the link above to apply directly."
)
_UNSUPPORTED_ATS_NOTE = (
    "We can only read application questions from Greenhouse-hosted postings right now. "
    "Use the link above to apply directly."
)


async def get_application_question_help(
    session: AsyncSession, application: Application, provider: AIProvider
) -> ApplicationQuestionsResponse:
    profile = await session.get(UserProfile, application.user_profile_id)
    job = await session.get(JobListing, application.job_listing_id)
    if profile is None or job is None:
        raise ValueError("Application references a missing profile or job listing.")

    match = detect_ats(job.url)
    if match is None:
        return ApplicationQuestionsResponse(ats=None, note=_UNSUPPORTED_ATS_NOTE)
    if match.ats == "lever":
        return ApplicationQuestionsResponse(ats="lever", note=_LEVER_NOTE)

    try:
        questions = await fetch_application_questions(match.identifiers["token"], match.identifiers["job_id"])
    except GreenhouseConnectionError as exc:
        return ApplicationQuestionsResponse(ats="greenhouse", note=str(exc))

    if not questions:
        return ApplicationQuestionsResponse(ats="greenhouse", note="No application questions found for this job.")

    # File uploads (resume/cover letter) have no meaningful AI-suggested
    # text answer -- skip them for the AI call but still show them below.
    answerable = [q for q in questions if q.field_type != "file"]

    answers_by_label: dict[str, ApplicationQuestionAnswer] = {}
    if answerable:
        profile_ctx = build_profile_context(profile)
        job_ctx = JobContext(title=job.title, company=job.company, location=job.location, description_text=job.description_text)
        suggestions = await provider.answer_application_questions(profile_ctx, job_ctx, answerable)
        answers_by_label = {s.label: s for s in suggestions}

    results = []
    for q in questions:
        suggestion = answers_by_label.get(q.label)
        results.append(
            ApplicationQuestionAnswer(
                label=q.label,
                required=q.required,
                field_type=q.field_type,
                options=q.options,
                suggested_answer=suggestion.suggested_answer if suggestion else "",
                parse_degraded=suggestion.parse_degraded if suggestion else False,
            )
        )

    return ApplicationQuestionsResponse(ats="greenhouse", answers=results)
