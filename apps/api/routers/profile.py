import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.config import get_settings
from apps.api.db.models.application import Application, ApplicationEvent
from apps.api.db.models.email import EmailDraft
from apps.api.db.models.profile import CoverLetterDocument, CVDocument, UserProfile
from apps.api.db.models.score import ScoreResult
from apps.api.db.session import get_session
from apps.api.schemas.profile import (
    CoverLetterDocumentRead,
    CVAutofillResponse,
    CVDocumentRead,
    ProfileCreateUpdate,
    ProfileRead,
)
from apps.api.services.cv_parser import SUPPORTED_MIME_TYPES, UnsupportedCVFormat, extract_text
from apps.api.services.pipeline.provider_selection import (
    NoActiveProviderError,
    get_provider_for_task,
)

router = APIRouter(prefix="/api/profile", tags=["profile"])


def _delete_file_on_disk(document: CVDocument | CoverLetterDocument) -> None:
    try:
        Path(document.file_path).unlink(missing_ok=True)
    except OSError:
        pass  # best-effort cleanup; removing the DB record is what matters


@router.get("", response_model=ProfileRead | None)
async def get_profile(session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(UserProfile))
    return result.first()


@router.post("", response_model=ProfileRead, status_code=201)
async def create_profile(payload: ProfileCreateUpdate, session: AsyncSession = Depends(get_session)):
    existing = (await session.exec(select(UserProfile))).first()
    if existing is not None:
        raise HTTPException(409, "A profile already exists; use PATCH /api/profile/{id} to update it.")
    profile = UserProfile(**payload.model_dump())
    session.add(profile)
    await session.commit()
    await session.refresh(profile)
    return profile


@router.patch("/{profile_id}", response_model=ProfileRead)
async def update_profile(
    profile_id: uuid.UUID, payload: ProfileCreateUpdate, session: AsyncSession = Depends(get_session)
):
    profile = await session.get(UserProfile, profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found")
    for field, value in payload.model_dump().items():
        setattr(profile, field, value)
    session.add(profile)
    await session.commit()
    await session.refresh(profile)
    return profile


@router.delete("/{profile_id}", status_code=204)
async def delete_profile(profile_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    """Deletes the profile and everything hanging off it: applications (and
    their events/scores/email drafts) and uploaded CVs (DB rows + files on
    disk). There's only ever one profile in this app, so this is effectively
    a full reset."""
    profile = await session.get(UserProfile, profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found")

    applications = (await session.exec(select(Application).where(Application.user_profile_id == profile_id))).all()
    for application in applications:
        events = (
            await session.exec(select(ApplicationEvent).where(ApplicationEvent.application_id == application.id))
        ).all()
        for event in events:
            await session.delete(event)
        scores = (await session.exec(select(ScoreResult).where(ScoreResult.application_id == application.id))).all()
        for score in scores:
            await session.delete(score)
        drafts = (await session.exec(select(EmailDraft).where(EmailDraft.application_id == application.id))).all()
        for draft in drafts:
            await session.delete(draft)
        await session.delete(application)

    cv_documents = (await session.exec(select(CVDocument).where(CVDocument.user_profile_id == profile_id))).all()
    for cv_document in cv_documents:
        _delete_file_on_disk(cv_document)
        await session.delete(cv_document)

    cover_letters = (
        await session.exec(select(CoverLetterDocument).where(CoverLetterDocument.user_profile_id == profile_id))
    ).all()
    for cover_letter in cover_letters:
        _delete_file_on_disk(cover_letter)
        await session.delete(cover_letter)

    await session.delete(profile)
    await session.commit()


@router.post("/{profile_id}/cv", response_model=CVDocumentRead, status_code=201)
async def upload_cv(profile_id: uuid.UUID, file: UploadFile, session: AsyncSession = Depends(get_session)):
    profile = await session.get(UserProfile, profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found")
    if file.content_type not in SUPPORTED_MIME_TYPES:
        raise HTTPException(400, f"Unsupported file type: {file.content_type}. Use PDF or DOCX.")

    file_bytes = await file.read()
    settings = get_settings()
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    stored_path = settings.uploads_dir / f"{uuid.uuid4()}_{file.filename}"
    stored_path.write_bytes(file_bytes)

    cv_document = CVDocument(
        user_profile_id=profile_id,
        filename=file.filename or "cv",
        file_path=str(stored_path),
        mime_type=file.content_type,
        parse_status="pending",
    )
    try:
        cv_document.parsed_text = extract_text(file_bytes, file.content_type)
        cv_document.parse_status = "success"
    except UnsupportedCVFormat:
        cv_document.parse_status = "failed"

    session.add(cv_document)
    if cv_document.parsed_text:
        profile.raw_cv_text = cv_document.parsed_text
        session.add(profile)
    await session.commit()
    await session.refresh(cv_document)
    return cv_document


@router.get("/{profile_id}/cv", response_model=list[CVDocumentRead])
async def list_cv_documents(profile_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(CVDocument).where(CVDocument.user_profile_id == profile_id))
    return result.all()


@router.delete("/{profile_id}/cv/{cv_document_id}", status_code=204)
async def delete_cv_document(
    profile_id: uuid.UUID, cv_document_id: uuid.UUID, session: AsyncSession = Depends(get_session)
):
    cv_document = await session.get(CVDocument, cv_document_id)
    if cv_document is None or cv_document.user_profile_id != profile_id:
        raise HTTPException(404, "CV document not found for this profile")
    _delete_file_on_disk(cv_document)
    await session.delete(cv_document)
    await session.commit()


@router.post("/{profile_id}/cover-letter", response_model=CoverLetterDocumentRead, status_code=201)
async def upload_cover_letter(profile_id: uuid.UUID, file: UploadFile, session: AsyncSession = Depends(get_session)):
    """Stores a ready-written cover letter file as-is (PDF/DOCX) -- unlike CV
    upload, there's no AI parsing step here, it's just kept for reuse when
    applying to jobs."""
    profile = await session.get(UserProfile, profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found")
    if file.content_type not in SUPPORTED_MIME_TYPES:
        raise HTTPException(400, f"Unsupported file type: {file.content_type}. Use PDF or DOCX.")

    file_bytes = await file.read()
    settings = get_settings()
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    stored_path = settings.uploads_dir / f"{uuid.uuid4()}_{file.filename}"
    stored_path.write_bytes(file_bytes)

    cover_letter = CoverLetterDocument(
        user_profile_id=profile_id,
        filename=file.filename or "cover-letter",
        file_path=str(stored_path),
        mime_type=file.content_type,
    )
    session.add(cover_letter)
    await session.commit()
    await session.refresh(cover_letter)
    return cover_letter


@router.get("/{profile_id}/cover-letter", response_model=list[CoverLetterDocumentRead])
async def list_cover_letters(profile_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(CoverLetterDocument).where(CoverLetterDocument.user_profile_id == profile_id))
    return result.all()


@router.delete("/{profile_id}/cover-letter/{cover_letter_id}", status_code=204)
async def delete_cover_letter(
    profile_id: uuid.UUID, cover_letter_id: uuid.UUID, session: AsyncSession = Depends(get_session)
):
    cover_letter = await session.get(CoverLetterDocument, cover_letter_id)
    if cover_letter is None or cover_letter.user_profile_id != profile_id:
        raise HTTPException(404, "Cover letter not found for this profile")
    _delete_file_on_disk(cover_letter)
    await session.delete(cover_letter)
    await session.commit()


@router.post("/{profile_id}/cv/{cv_document_id}/autofill", response_model=CVAutofillResponse)
async def autofill_profile_from_cv(
    profile_id: uuid.UUID, cv_document_id: uuid.UUID, session: AsyncSession = Depends(get_session)
):
    """Runs AI extraction over an already-uploaded CV and returns the result
    for the user to review -- this does NOT write to the profile. The
    frontend lets the user apply (and further edit) the suggestions before
    anything is saved, so a bad AI guess never silently overwrites accurate
    data already on file."""
    cv_document = await session.get(CVDocument, cv_document_id)
    if cv_document is None or cv_document.user_profile_id != profile_id:
        raise HTTPException(404, "CV document not found for this profile")
    if not cv_document.parsed_text:
        raise HTTPException(400, "This CV has no extracted text to analyze (parsing may have failed on upload).")

    try:
        provider = await get_provider_for_task(session, "cv_parse")
    except NoActiveProviderError as exc:
        raise HTTPException(400, str(exc)) from exc

    extraction = await provider.parse_cv_text(cv_document.parsed_text)
    return CVAutofillResponse(**extraction.model_dump())
