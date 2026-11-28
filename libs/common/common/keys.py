import uuid

UPLOAD_PREFIX = "uploads/"
PROCESSED_PREFIX = "processed/"


def image_id_from_upload_key(key: str) -> str:
    if not key.startswith(UPLOAD_PREFIX):
        raise ValueError(f"not an upload key: {key!r}")
    image_id = key.removeprefix(UPLOAD_PREFIX)
    try:
        parsed = uuid.UUID(image_id)
    except ValueError:
        raise ValueError(f"upload key doesn't end in a UUID: {key!r}") from None
    if str(parsed) != image_id:
        raise ValueError(f"upload key's UUID isn't in canonical form: {key!r}")
    return image_id


def upload_key(image_id: str) -> str:
    return f"{UPLOAD_PREFIX}{image_id}"


def processed_key(image_id: str) -> str:
    return f"{PROCESSED_PREFIX}{image_id}"
