from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    UserCreationForm,
    UsernameField,
)
from django.core.exceptions import ValidationError

from .models import USERNAME_MAX_LENGTH, USERNAME_MIN_LENGTH, USERNAME_RULE_TEXT, User

# HTML5 copies of the server rules (PDF 4.1: pattern/title/minlength go in the
# widget attrs). The server rules themselves live on the model field
# (username), the form fields below and AUTH_PASSWORD_VALIDATORS (password).
USERNAME_HTML_PATTERN = "[A-Za-z0-9_]+"
PASSWORD_HTML_PATTERN = r"(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}"
PASSWORD_RULE_TEXT = (
    "At least 8 characters, including an uppercase letter, "
    "a lowercase letter and a digit."
)

# Only the two Project 2 roles. The empty first option makes the browser's
# "required" check meaningful; the server rejects "" and any other value.
ROLE_CHOICES = [("", "Select a role")] + list(User.Role.choices)

GENERIC_LOGIN_ERROR = "Invalid username or password."


class SignUpForm(UserCreationForm):
    """Sign-up form: UserCreationForm subclass (hashes the password on save)."""

    email = forms.EmailField(
        label="Email",
        required=True,
        max_length=254,
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "email",
                "placeholder": "you@example.com",
            }
        ),
    )
    role = forms.ChoiceField(
        label="Role",
        choices=ROLE_CHOICES,
        required=True,
        error_messages={
            "required": "Please choose a role.",
            "invalid_choice": "Please choose User or Administrator.",
        },
    )

    error_messages = {
        **UserCreationForm.error_messages,
        "password_mismatch": "Passwords do not match.",
    }

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "role")
        field_classes = {"username": UsernameField}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        username = self.fields["username"]
        username.help_text = USERNAME_RULE_TEXT
        username.widget.attrs.update(
            {
                "minlength": USERNAME_MIN_LENGTH,
                "maxlength": USERNAME_MAX_LENGTH,
                "pattern": USERNAME_HTML_PATTERN,
                "title": USERNAME_RULE_TEXT,
                "placeholder": "Username",
            }
        )

        password1 = self.fields["password1"]
        password1.label = "Password"
        password1.help_text = PASSWORD_RULE_TEXT
        password1.widget.attrs.update(
            {
                "minlength": 8,
                "pattern": PASSWORD_HTML_PATTERN,
                "title": PASSWORD_RULE_TEXT,
                "placeholder": "Password",
            }
        )

        password2 = self.fields["password2"]
        password2.label = "Confirm password"
        password2.help_text = "Enter the same password again."
        password2.widget.attrs.update({"placeholder": "Confirm password"})

    def clean_username(self):
        """Reject a username already used, ignoring case (username__iexact)."""
        username = self.cleaned_data.get("username", "")
        if username and User.objects.filter(username__iexact=username).exists():
            raise ValidationError("This username is already taken.", code="unique")
        return username

    def clean_email(self):
        """Email is required and unique, ignoring case (email__iexact)."""
        email = User.objects.normalize_email(self.cleaned_data.get("email", ""))
        if email and User.objects.filter(email__iexact=email).exists():
            raise ValidationError("This email is already registered.", code="unique")
        return email

    def clean_role(self):
        """Second guard on top of ChoiceField: only 'user' or 'admin'."""
        role = self.cleaned_data.get("role")
        if role not in User.Role.values:
            raise ValidationError(
                "Please choose User or Administrator.", code="invalid_choice"
            )
        return role

    def clean(self):
        # UserCreationForm.clean() compares password1 and password2 on the
        # server (adds "Passwords do not match." to password2), so the match is
        # enforced even when the JavaScript comparison was bypassed.
        return super().clean()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data["role"]
        # A self-registered account never receives Django admin privileges,
        # whatever the POST contains.
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
            self.save_m2m()
        return user


class LoginForm(AuthenticationForm):
    """AuthenticationForm with one generic failure message and optional remember-me."""

    remember_me = forms.BooleanField(
        label="Remember me",
        required=False,
    )

    error_messages = {
        "invalid_login": GENERIC_LOGIN_ERROR,
        # Inactive accounts get the same message so nothing is revealed.
        "inactive": GENERIC_LOGIN_ERROR,
    }

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        self.fields["username"].label = "Username"
        self.fields["username"].widget.attrs.update({"placeholder": "Username"})
        self.fields["password"].widget.attrs.update({"placeholder": "Password"})
