import re
from flask import request

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class ValidationError(Exception):
    """Raised when incoming request data fails validation."""


def get_json_body() -> dict:
    """Parse and validate that the request body is a JSON object."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a valid JSON object.")
    return data


def validate_non_empty_str(
    value, field_name: str, min_length: int = 1, max_length: int | None = None
) -> str:
    """Ensure a field is a non-empty string within optional length bounds."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"'{field_name}' is required and must be a non-empty string.")
    cleaned = value.strip()
    if len(cleaned) < min_length:
        raise ValidationError(
            f"'{field_name}' must be at least {min_length} characters long."
        )
    if max_length is not None and len(cleaned) > max_length:
        raise ValidationError(
            f"'{field_name}' must not exceed {max_length} characters."
        )
    return cleaned


def validate_email(value) -> str:
    """Validate and normalize an email address."""
    cleaned = validate_non_empty_str(value, "email", max_length=255).lower()
    if not EMAIL_REGEX.match(cleaned):
        raise ValidationError("'email' must be a valid email address.")
    return cleaned


def validate_enum(value, allowed_values: tuple[str, ...], field_name: str) -> str:
    """Match a string value case-insensitively against allowed canonical choices."""
    if not isinstance(value, str) or not value.strip():
        allowed = ", ".join(allowed_values)
        raise ValidationError(f"'{field_name}' must be one of: {allowed}.")
    lookup = {item.lower(): item for item in allowed_values}
    canonical = lookup.get(value.strip().lower())
    if canonical is None:
        allowed = ", ".join(allowed_values)
        raise ValidationError(f"Invalid {field_name}. Allowed values: {allowed}.")
    return canonical
