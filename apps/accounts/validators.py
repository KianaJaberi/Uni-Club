from django.core.validators import RegexValidator

ELEVEN_DIGITS_LENGTH = 11
ELEVEN_DIGITS_REGEX = rf"^[0-9]{{{ELEVEN_DIGITS_LENGTH}}}$"

validate_eleven_digits = RegexValidator(
    regex=ELEVEN_DIGITS_REGEX,
    message="Must be exactly 11 digits.",
    code="invalid_eleven_digits",
)
