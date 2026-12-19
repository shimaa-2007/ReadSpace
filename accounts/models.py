from django.contrib.auth.models import AbstractUser
from django.core.validators import MinLengthValidator, RegexValidator
from django.db import models
from django.db.models.functions import Lower

# Sign-up username rules (PDF section 4.2): 3-20 characters, letters, digits
# and underscores only. Declared once here; the ModelForm enforces them on the
# server and the form widget repeats them as HTML5 attributes for the browser.
USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 20
USERNAME_REGEX = r"^[A-Za-z0-9_]+$"
USERNAME_RULE_TEXT = (
    "3 to 20 characters: letters, digits and underscores only."
)

username_validators = [
    MinLengthValidator(USERNAME_MIN_LENGTH),
    RegexValidator(
        regex=USERNAME_REGEX,
        message="Username may contain only letters, digits and underscores.",
        code="invalid_username",
    ),
]


class User(AbstractUser):
    class Role(models.TextChoices):
        USER = "user", "User"
        ADMIN = "admin", "Administrator"

    username = models.CharField(
        "username",
        max_length=USERNAME_MAX_LENGTH,
        unique=True,
        validators=username_validators,
        help_text=USERNAME_RULE_TEXT,
        error_messages={"unique": "A user with that username already exists."},
    )
    # Required (blank=False) and unique ignoring case through the
    # UniqueConstraint on Lower("email") below.
    email = models.EmailField("email address", max_length=254)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.USER,
    )

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(
                Lower("username"),
                name="accounts_user_username_ci_unique",
                violation_error_message="A user with that username already exists.",
            ),
            models.UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_ci_unique",
                violation_error_message="A user with that email already exists.",
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=["user", "admin"]),
                name="accounts_user_role_valid",
                violation_error_message="Role must be User or Administrator.",
            ),
        ]

    @property
    def is_library_admin(self):
        """Site admin role (pages 7 and 8). Independent of is_staff/is_superuser."""
        return self.role == self.Role.ADMIN

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
