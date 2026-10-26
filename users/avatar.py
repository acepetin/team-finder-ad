import random
import uuid
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

AVATAR_SIZE = 256
FONT_PATH = settings.BASE_DIR / "static" / "fonts" / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
BACKGROUND_COLORS = [
    "#5B7DB1",
    "#6A8E7F",
    "#8E7DBE",
    "#C17C74",
    "#5E9AA8",
    "#A88B5E",
    "#7A8B99",
    "#9C6B8E",
]


def generate_avatar(name):
    letter = name[:1].upper()
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), random.choice(BACKGROUND_COLORS))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(FONT_PATH), AVATAR_SIZE // 2)
    draw.text((AVATAR_SIZE / 2, AVATAR_SIZE / 2), letter, fill="white", font=font, anchor="mm")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"avatar_{uuid.uuid4()}.png")
