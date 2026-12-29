from apps.api.db.models.profile import UserProfile
from apps.api.services.pipeline.context import build_profile_context


def test_build_profile_context_includes_email_and_converts_history():
    profile = UserProfile(
        full_name="Ada Lovelace",
        email="ada@example.com",
        phone="555-0100",
        skills=["Python"],
        work_experience=[{"company": "Acme", "title": "Engineer", "current": True}],
        education=[{"school": "Cambridge"}],
    )

    ctx = build_profile_context(profile)

    assert ctx.full_name == "Ada Lovelace"
    assert ctx.email == "ada@example.com"
    assert ctx.phone == "555-0100"
    assert ctx.work_experience[0].company == "Acme"
    assert ctx.work_experience[0].current is True
    assert ctx.education[0].school == "Cambridge"
