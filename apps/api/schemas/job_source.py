import uuid

from pydantic import BaseModel


class JobSourceConfigCreate(BaseModel):
    source: str  # e.g. "adzuna"
    app_id: str | None = None
    app_key: str | None = None  # plaintext in the request only; encrypted before storage
    default_country: str = "us"
    is_active: bool = True


class JobSourceConfigRead(BaseModel):
    id: uuid.UUID
    source: str
    app_id: str | None = None
    app_key_preview: str | None = None
    default_country: str
    is_active: bool
