import uuid

from pydantic import BaseModel


class OutreachTemplateCreate(BaseModel):
    title: str
    category: str | None = None
    subject: str
    body_text: str


class OutreachTemplateRead(OutreachTemplateCreate):
    id: uuid.UUID
