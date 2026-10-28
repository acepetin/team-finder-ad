import random
import uuid
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

from team_finder.constants import AVATAR_SIZE, AVATAR_TEXT_COLOR, AvatarColor

FONT_PATH = settings.BASE_DIR / "static" / "fonts" / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"


def generate_avatar(name):
    letter = name[:1].upper()
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), random.choice(list(AvatarColor)))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(FONT_PATH), AVATAR_SIZE // 2)
    draw.text(
        (AVATAR_SIZE / 2, AVATAR_SIZE / 2), letter, fill=AVATAR_TEXT_COLOR, font=font, anchor="mm"
    )
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"avatar_{uuid.uuid4()}.png")
