import uuid

from common.keys import image_id_from_upload_key, upload_key


def test_image_id_survives_round_trip():
    image_id = str(uuid.uuid4())
    assert image_id_from_upload_key(upload_key(image_id)) == image_id
