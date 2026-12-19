import re

from django.core.exceptions import ValidationError


class PasswordStrengthValidator:
    """
    Password strength rule from the Phase 3 brief: at least 8 characters with
    at least one uppercase letter, one lowercase letter and one digit.

    Listed in settings.AUTH_PASSWORD_VALIDATORS, so UserCreationForm runs it on
    every sign-up even when the browser checks were bypassed.
    """

    def __init__(self, min_length=8):
        self.min_length = min_length

    def validate(self, password, user=None):
        errors = []
        if len(password) < self.min_length:
            errors.append(
                ValidationError(
                    "Password must be at least %(min_length)d characters long.",
                    code="password_too_short",
                    params={"min_length": self.min_length},
                )
            )
        if not re.search(r"[A-Z]", password):
            errors.append(
                ValidationError(
                    "Password must contain at least one uppercase letter.",
                    code="password_no_upper",
                )
            )
        if not re.search(r"[a-z]", password):
            errors.append(
                ValidationError(
                    "Password must contain at least one lowercase letter.",
                    code="password_no_lower",
                )
            )
        if not re.search(r"[0-9]", password):
            errors.append(
                ValidationError(
                    "Password must contain at least one digit.",
                    code="password_no_digit",
                )
            )
        if errors:
            raise ValidationError(errors)

    def get_help_text(self):
        return (
            f"Your password must contain at least {self.min_length} characters, "
            "including an uppercase letter, a lowercase letter and a digit."
        )
