import phonenumbers
from phonenumbers import NumberParseException, PhoneNumberFormat

from app.config import settings


def normalize_phone(raw: str) -> str:
    """'98765 43210' / '09876543210' / '+91 98765 43210' -> '+919876543210'."""
    try:
        number = phonenumbers.parse(raw, settings.default_region)
    except NumberParseException:
        raise ValueError("Invalid phone number")
    if not phonenumbers.is_valid_number(number):
        raise ValueError("Invalid phone number")
    return phonenumbers.format_number(number, PhoneNumberFormat.E164)
