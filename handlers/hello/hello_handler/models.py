from typing import Literal

from pydantic import BaseModel

from common.models import Status


class UploadRequest(BaseModel):
    content_type: Literal["image/jpeg", "image/png", "image/webp", "image/heic"]
    size: int | None = None


class UploadResponse(BaseModel):
    image_id: str
    upload_url: str


class StatusResponse(BaseModel):
    image_id: str
    status: Status
    failure_reason: str | None = None
    image_url: str | None = None
