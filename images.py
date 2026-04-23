import io
import logging
from google import genai
from google.genai import types
from config import GOOGLE_API_KEY, IMAGE_MODEL

log = logging.getLogger(__name__)

client = genai.Client(api_key=GOOGLE_API_KEY)


def generate_image(prompt):
    """Generate an image using Nano Banana 2 and return the raw PNG bytes."""
    log.info("Sending prompt to Nano Banana 2")

    response = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=[prompt],
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE", "TEXT"],
        ),
    )

    for part in response.parts:
        if part.inline_data is not None:
            log.info(f"Image generated ({len(part.inline_data.data)} bytes)")
            return part.inline_data.data

    log.error("Nano Banana returned no image data")
    raise RuntimeError("Image generation returned no image")
