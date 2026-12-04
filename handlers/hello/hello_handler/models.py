from pydantic import BaseModel

from common.models import Status


class UploadResponse(BaseModel):
    image_id: str
    upload_url: str


class StatusResponse(BaseModel):
    image_id: str
    status: Status
    failure_reason: str | None = None
