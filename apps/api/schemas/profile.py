import uuid

from pydantic import BaseModel


class WorkExperienceItem(BaseModel):
    company: str
    title: str
    location: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    current: bool = False
    description: str | None = None


class EducationItem(BaseModel):
    school: str
    degree: str | None = None
    field_of_study: str | None = None
    start_date: str | None = None
    end_date: str | None = None


class ProfileCreateUpdate(BaseModel):
    full_name: str
    email: str
    phone: str | None = None
    location: str | None = None
    headline: str | None = None
    summary: str | None = None
    linkedin_url: str | None = None
    portfolio_url: str | None = None
    github_url: str | None = None
    work_authorization: str | None = None
    willing_to_relocate: bool | None = None
    skills: list[str] = []
    years_experience: float | None = None
    desired_roles: list[str] = []
    desired_locations: list[str] = []
    salary_expectation_min: int | None = None
    salary_expectation_max: int | None = None
    remote_preference: str | None = None
    work_experience: list[WorkExperienceItem] = []
    education: list[EducationItem] = []
    raw_cv_text: str | None = None


class ProfileRead(ProfileCreateUpdate):
    id: uuid.UUID


class CVDocumentRead(BaseModel):
    id: uuid.UUID
    user_profile_id: uuid.UUID
    filename: str
    mime_type: str
    parse_status: str
    parsed_text: str | None = None


class CoverLetterDocumentRead(BaseModel):
    id: uuid.UUID
    user_profile_id: uuid.UUID
    filename: str
    mime_type: str


class CVAutofillResponse(BaseModel):
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    headline: str | None = None
    summary: str | None = None
    linkedin_url: str | None = None
    skills: list[str] = []
    years_experience: float | None = None
    work_experience: list[WorkExperienceItem] = []
    education: list[EducationItem] = []
    parse_degraded: bool = False
