import re
from urllib.parse import urlparse

from django.core.exceptions import ValidationError


def validate_github_url(url):
    if url and urlparse(url).hostname not in ("github.com", "www.github.com"):
        raise ValidationError("Ссылка должна вести на GitHub")


def normalize_phone(phone):
    if not re.fullmatch(r"(8|\+7)\d{10}", phone):
        raise ValidationError("Номер телефона должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX")
    if phone.startswith("8"):
        phone = "+7" + phone[1:]
    return phone
