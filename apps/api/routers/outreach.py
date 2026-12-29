import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.db.models.outreach import OutreachTemplate
from apps.api.db.session import get_session
from apps.api.schemas.outreach import OutreachTemplateCreate, OutreachTemplateRead

router = APIRouter(prefix="/api/outreach-templates", tags=["outreach"])


@router.get("", response_model=list[OutreachTemplateRead])
async def list_templates(session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(OutreachTemplate).order_by(OutreachTemplate.created_at))
    return result.all()


@router.post("", response_model=OutreachTemplateRead, status_code=201)
async def create_template(payload: OutreachTemplateCreate, session: AsyncSession = Depends(get_session)):
    template = OutreachTemplate(**payload.model_dump())
    session.add(template)
    await session.commit()
    await session.refresh(template)
    return template


@router.patch("/{template_id}", response_model=OutreachTemplateRead)
async def update_template(
    template_id: uuid.UUID, payload: OutreachTemplateCreate, session: AsyncSession = Depends(get_session)
):
    template = await session.get(OutreachTemplate, template_id)
    if template is None:
        raise HTTPException(404, "Template not found")
    for field, value in payload.model_dump().items():
        setattr(template, field, value)
    session.add(template)
    await session.commit()
    await session.refresh(template)
    return template


@router.delete("/{template_id}", status_code=204)
async def delete_template(template_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    template = await session.get(OutreachTemplate, template_id)
    if template is None:
        raise HTTPException(404, "Template not found")
    await session.delete(template)
    await session.commit()
