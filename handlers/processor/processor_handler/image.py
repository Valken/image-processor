from io import BytesIO

from PIL import Image, ImageOps


class InvalidImageError(Exception):
    """The upload can't be converted, no point in trying"""


def convert_image_to_webp(image_data: BytesIO) -> BytesIO:
    try:
        image = Image.open(image_data)
        image.load()  # Decode now to see if there's problems with the image
    except Image.DecompressionBombError as e:
        raise InvalidImageError("image dimensions too large") from e
    except OSError as e:
        raise InvalidImageError("unsupported or corrupted image") from e

    source_image = ImageOps.exif_transpose(image)

    width, height = source_image.size
    aspect_ratio = width / height
    target_width = 400
    target_height = int(target_width / aspect_ratio)

    resized_image = source_image.resize((target_width, target_height))

    buffer = BytesIO()
    resized_image.save(buffer, format="WEBP", quality=85)
    buffer.seek(0)

    return buffer
