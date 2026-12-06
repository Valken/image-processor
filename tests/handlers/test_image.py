"""Pure image conversion tests: no S3, no DynamoDB, no moto."""

from io import BytesIO

import pytest
from PIL import Image

from processor_handler.image import InvalidImageError, convert_image_to_webp

from .builders import make_image

ORIENTATION = 0x0112  # EXIF tag


def make_oriented_jpeg(orientation: int) -> BytesIO:
    """An 800x400 white JPEG with a red square in the top-left of its pixels."""
    image = Image.new("RGB", (800, 400), "white")
    image.paste((255, 0, 0), (0, 0, 200, 200))
    exif = Image.Exif()
    exif[ORIENTATION] = orientation
    buffer = BytesIO()
    image.save(buffer, "JPEG", exif=exif)
    buffer.seek(0)
    return buffer


def red_corners(image: Image.Image) -> list[str]:
    # Sample 10px in from each corner; "red" is approximate because JPEG and
    # WebP compression shift colours slightly.
    rgb = image.convert("RGB")
    w, h = rgb.size
    points = {
        "tl": (10, 10),
        "tr": (w - 10, 10),
        "bl": (10, h - 10),
        "br": (w - 10, h - 10),
    }
    return [
        name
        for name, point in points.items()
        if (pixel := rgb.getpixel(point))[0] > 200 and pixel[1] < 80
    ]


def test_truncated_image_is_invalid():
    data = make_image()
    truncated = BytesIO(data[: len(data) // 2])

    with pytest.raises(InvalidImageError, match="unsupported or corrupted image"):
        convert_image_to_webp(truncated)


def test_non_image_is_invalid():
    with pytest.raises(InvalidImageError):
        convert_image_to_webp(BytesIO(b"definitely not an image"))


@pytest.mark.parametrize(
    ("orientation", "corner", "tall"),
    [
        (1, "tl", False),  # no rotation: the control case
        (3, "br", False),  # rotate 180 (an upside-down phone photo)
        (6, "tr", True),  # rotate 90 clockwise (a portrait phone photo)
    ],
)
def test_exif_orientation_is_applied(orientation, corner, tall):
    output = Image.open(convert_image_to_webp(make_oriented_jpeg(orientation)))

    assert red_corners(output) == [corner]
    assert (output.height > output.width) is tall
