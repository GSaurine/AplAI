"""Builds the AI-provider-facing ProfileContext from a persisted UserProfile.
Centralized so every pipeline step (scoring, drafting, application
questions) sends the AI the same complete picture of the candidate instead
of each call site re-listing (and inevitably drifting on) which fields to
include.
"""

from apps.api.ai_providers.base import EducationDTO, ProfileContext, WorkExperienceDTO
from apps.api.db.models.profile import UserProfile


def build_profile_context(profile: UserProfile) -> ProfileContext:
    return ProfileContext(
        full_name=profile.full_name,
        email=profile.email,
        headline=profile.headline,
        summary=profile.summary,
        skills=profile.skills,
        years_experience=profile.years_experience,
        raw_cv_text=profile.raw_cv_text,
        location=profile.location,
        phone=profile.phone,
        linkedin_url=profile.linkedin_url,
        work_authorization=profile.work_authorization,
        willing_to_relocate=profile.willing_to_relocate,
        work_experience=[WorkExperienceDTO(**w) for w in profile.work_experience],
        education=[EducationDTO(**e) for e in profile.education],
    )
