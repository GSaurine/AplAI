from sqlmodel import select

from apps.api.db.models.application import Application, ApplicationEvent
from apps.api.db.models.job import JobListing
from apps.api.db.models.profile import UserProfile
from apps.api.job_sources.dedupe import compute_dedupe_hash
from apps.api.services.pipeline.score import score_application
from tests.fakes import FakeAIProvider


async def _seed_application(session, mode="semi_auto") -> Application:
    profile = UserProfile(full_name="Ada Lovelace", email="ada@example.com", skills=["Python", "SQL"])
    job = JobListing(
        source="manual",
        title="Backend Engineer",
        company="Acme",
        description_text="Looking for someone with Python and SQL experience.",
        url="https://example.com/job",
        dedupe_hash=compute_dedupe_hash("Backend Engineer", "Acme", "https://example.com/job"),
    )
    session.add(profile)
    session.add(job)
    await session.flush()

    application = Application(job_listing_id=job.id, user_profile_id=profile.id, mode=mode, status="discovered")
    session.add(application)
    await session.commit()
    await session.refresh(application)
    return application


async def test_score_application_creates_score_result_and_advances_status(session):
    application = await _seed_application(session)

    score = await score_application(session, application, FakeAIProvider())

    assert score.fit_score == 80  # FakeAIProvider matches "Python"/"SQL" against the description
    assert score.matched_skills == ["Python", "SQL"]

    await session.refresh(application)
    assert application.status == "scored"

    events = (
        await session.exec(select(ApplicationEvent).where(ApplicationEvent.application_id == application.id))
    ).all()
    assert any(e.to_status == "scored" for e in events)


async def test_score_application_marks_full_auto_events_as_scheduler_actor(session):
    application = await _seed_application(session, mode="full_auto")

    await score_application(session, application, FakeAIProvider())

    events = (
        await session.exec(select(ApplicationEvent).where(ApplicationEvent.application_id == application.id))
    ).all()
    scored_event = next(e for e in events if e.to_status == "scored")
    assert scored_event.actor == "scheduler"
