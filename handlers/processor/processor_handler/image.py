from io import BytesIO

from PIL import Image


def convert_image_to_webp(imageData: BytesIO) -> BytesIO:
    source_image = Image.open(imageData)

    width, height = source_image.size
    aspect_ratio = width / height
    target_width = 400
    target_height = int(target_width / aspect_ratio)

    resized_image = source_image.resize((target_width, target_height))

    # Save image to buffer instead of disk
    buffer = BytesIO()
    resized_image.save(buffer, format="WEBP", quality=85)
    buffer.seek(0)

    return buffer
