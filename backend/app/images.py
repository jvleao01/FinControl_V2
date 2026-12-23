import warnings
from io import BytesIO

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps

MAX_BYTES = 2 * 1024 * 1024
MAX_PIXELS = 25_000_000
FORMATS = ("PNG", "JPEG", "WEBP")


def process_image(data: bytes, max_side: int) -> tuple[bytes, str]:
    """Regrava a imagem em WebP: valida o conteudo e descarta metadados."""
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "A imagem deve ter no máximo 2 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            image = Image.open(BytesIO(data), formats=FORMATS)
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("imagem grande demais")
            image = ImageOps.exif_transpose(image).convert("RGBA")
        image.thumbnail((max_side, max_side))
        output = BytesIO()
        image.save(output, "WEBP", quality=88)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "Envie uma imagem PNG, JPEG ou WebP válida.") from None
    return output.getvalue(), "image/webp"


def read_image(upload: UploadFile, max_side: int) -> tuple[bytes, str]:
    return process_image(upload.file.read(MAX_BYTES + 1), max_side)
