"""Validated private images shared by school document and homework workflows."""

import base64
import binascii
import io
import warnings

from PIL import Image, UnidentifiedImageError

from daymark.core.errors import DomainError, require

MAX_BYTES = 5 * 1024 * 1024


def sanitize_image(encoded):
    try:
        raw = base64.b64decode(encoded, validate=True)
        require(0 < len(raw) <= MAX_BYTES, "Attach an image smaller than 5 MB.")
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as original:
                require(
                    original.format in {"PNG", "JPEG"},
                    "Only actual PNG or JPEG images are accepted.",
                )
                require(
                    original.width * original.height <= 16000000,
                    "Image dimensions exceed 16 million pixels.",
                )
                original.load()
                clean = Image.new("RGB", original.size, "white")
                if original.mode in {"RGBA", "LA"}:
                    clean.paste(
                        original.convert("RGBA"), mask=original.convert("RGBA").getchannel("A")
                    )
                else:
                    clean.paste(original.convert("RGB"))
                output = io.BytesIO()
                clean.save(output, format="JPEG", quality=88)
                return output.getvalue()
    except DomainError:
        raise
    except (
        binascii.Error,
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        require(False, "This attachment is not a safe, readable PNG or JPEG image.")
