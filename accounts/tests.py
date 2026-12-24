from pathlib import Path
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .forms import GENERIC_LOGIN_ERROR, LoginForm, SignUpForm
from .validators import PasswordStrengthValidator
from .views import get_role_home_url

User = get_user_model()

STRONG_PASSWORD = "Shelf2026Read"
USER_HOME = "/books/"
ADMIN_HOME = "/manage/books/"


def signup_data(**overrides):
    data = {
        "username": "reader_one",
        "email": "reader@example.com",
        "role": "user",
        "password1": STRONG_PASSWORD,
        "password2": STRONG_PASSWORD,
    }
    data.update(overrides)
    return data


def make_user(username="existing", email="existing@example.com", role="user", password=STRONG_PASSWORD):
    return User.objects.create_user(username=username, email=email, password=password, role=role)


class SettingsTests(TestCase):
    def test_required_settings(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "accounts.User")
        self.assertTrue(settings.SESSION_EXPIRE_AT_BROWSER_CLOSE)
        self.assertEqual(settings.DATABASES["default"]["ENGINE"], "django.db.backends.sqlite3")
        self.assertEqual(settings.LOGIN_URL, "accounts:login")

    def test_strength_validator_registered(self):
        names = [v["NAME"] for v in settings.AUTH_PASSWORD_VALIDATORS]
        self.assertIn("accounts.validators.PasswordStrengthValidator", names)

    def test_named_account_urls(self):
        self.assertEqual(reverse("accounts:signup"), "/accounts/signup/")
        self.assertEqual(reverse("accounts:login"), "/accounts/login/")
        self.assertEqual(reverse("accounts:logout"), "/accounts/logout/")
        self.assertEqual(reverse("accounts:check_username"), "/accounts/check-username/")
        self.assertEqual(reverse("accounts:check_email"), "/accounts/check-email/")


class UserModelTests(TestCase):
    def test_default_role_and_str(self):
        user = make_user()
        self.assertEqual(user.role, User.Role.USER)
        self.assertEqual(str(user), "existing (User)")
        self.assertFalse(user.is_library_admin)

    def test_admin_role_str(self):
        user = make_user(role="admin")
        self.assertEqual(str(user), "existing (Administrator)")
        self.assertTrue(user.is_library_admin)
        self.assertFalse(user.is_staff)

    def test_username_rules_on_model(self):
        self.assertEqual(User._meta.get_field("username").max_length, 20)
        for bad in ["ab", "has space", "bad-dash", "a" * 21]:
            user = User(username=bad, email=f"{len(bad)}@example.com")
            user.set_password(STRONG_PASSWORD)
            with self.assertRaises(ValidationError, msg=bad) as ctx:
                user.full_clean()
            self.assertIn("username", ctx.exception.message_dict)

    def test_case_insensitive_username_db_constraint(self):
        make_user(username="Reader", email="a@example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(username="reader", email="b@example.com", password=STRONG_PASSWORD)

    def test_case_insensitive_email_db_constraint(self):
        make_user(username="first", email="Same@Example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(username="second", email="same@example.com", password=STRONG_PASSWORD)

    def test_role_db_constraint(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(username="hacker", email="h@example.com", password=STRONG_PASSWORD, role="superadmin")


class PasswordStrengthValidatorTests(TestCase):
    def setUp(self):
        self.validator = PasswordStrengthValidator()

    def test_accepts_strong_password(self):
        self.validator.validate(STRONG_PASSWORD)
        validate_password(STRONG_PASSWORD)

    def test_rejects_weak_passwords(self):
        cases = {
            "Ab1defg": "password_too_short",
            "abcdefg1": "password_no_upper",
            "ABCDEFG1": "password_no_lower",
            "Abcdefgh": "password_no_digit",
        }
        for password, code in cases.items():
            with self.assertRaises(ValidationError, msg=password) as ctx:
                self.validator.validate(password)
            self.assertIn(code, [e.code for e in ctx.exception.error_list])

    def test_help_text(self):
        self.assertIn("8 characters", self.validator.get_help_text())


class SignUpFormTests(TestCase):
    def test_valid_form_creates_hashed_user_with_role(self):
        form = SignUpForm(data=signup_data(role="admin"))
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.role, "admin")
        self.assertNotEqual(user.password, STRONG_PASSWORD)
        self.assertTrue(user.check_password(STRONG_PASSWORD))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_only_two_role_choices(self):
        form = SignUpForm()
        values = [value for value, _ in form.fields["role"].choices if value]
        self.assertEqual(values, ["user", "admin"])

    def test_rejects_unknown_or_missing_role(self):
        for role in ["superuser", "staff", "Administrator", ""]:
            form = SignUpForm(data=signup_data(role=role))
            self.assertFalse(form.is_valid(), role)
            self.assertIn("role", form.errors)

    def test_username_rules(self):
        for username in ["ab", "a" * 21, "bad name", "bad-name", "bad@name", "   "]:
            form = SignUpForm(data=signup_data(username=username))
            self.assertFalse(form.is_valid(), username)
            self.assertIn("username", form.errors)

    def test_username_boundaries_accepted(self):
        for i, username in enumerate(["abc", "A" * 20, "user_1"]):
            form = SignUpForm(data=signup_data(username=username, email=f"u{i}@example.com"))
            self.assertTrue(form.is_valid(), form.errors)

    def test_username_unique_ignoring_case(self):
        make_user(username="Reader_One", email="other@example.com")
        form = SignUpForm(data=signup_data(username="reader_one"))
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["username"], ["This username is already taken."])

    def test_email_required_valid_and_unique_ignoring_case(self):
        self.assertIn("email", SignUpForm(data=signup_data(email="")).errors)
        self.assertIn("email", SignUpForm(data=signup_data(email="not-an-email")).errors)
        make_user(username="someone", email="Reader@Example.com")
        form = SignUpForm(data=signup_data(email="reader@EXAMPLE.com"))
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["email"], ["This email is already registered."])

    def test_password_mismatch(self):
        form = SignUpForm(data=signup_data(password2="Different2026X"))
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["password2"], ["Passwords do not match."])

    def test_password_strength_enforced(self):
        form = SignUpForm(data=signup_data(password1="weakpass", password2="weakpass"))
        self.assertFalse(form.is_valid())
        self.assertIn("password2", form.errors)

    def test_html5_attributes_rendered(self):
        html = str(SignUpForm())
        self.assertIn('maxlength="20"', html)
        self.assertIn('minlength="3"', html)
        self.assertIn('pattern="[A-Za-z0-9_]+"', html)
        self.assertIn('type="email"', html)
        self.assertIn("required", html)
        self.assertNotIn("novalidate", html)


class SignUpViewTests(TestCase):
    url = reverse("accounts:signup")

    def test_get_renders_template(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/signup.html")
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertContains(response, 'data-username-check-url="/accounts/check-username/"')
        self.assertContains(response, 'data-email-check-url="/accounts/check-email/"')
        self.assertNotContains(response, "novalidate")

    def test_successful_signup_redirects_to_login_with_message(self):
        response = self.client.post(self.url, signup_data(), follow=True)
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertTrue(User.objects.filter(username="reader_one", role="user").exists())
        self.assertIn("Please log in", " ".join(str(m) for m in response.context["messages"]))

    def test_tampered_privilege_fields_are_ignored(self):
        data = signup_data(role="admin", is_staff="on", is_superuser="on", is_active="")
        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("accounts:login"), fetch_redirect_response=False)
        user = User.objects.get(username="reader_one")
        self.assertEqual(user.role, "admin")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.is_active)

    def test_invalid_post_rerenders_with_errors_and_keeps_input(self):
        make_user(username="Taken_Name", email="taken@example.com")
        data = signup_data(username="taken_name", email="TAKEN@example.com", password2="Mismatch2026X")
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 1)
        self.assertContains(response, 'class="errorlist"')
        self.assertContains(response, "This username is already taken.")
        self.assertContains(response, "This email is already registered.")
        self.assertContains(response, "Passwords do not match.")
        self.assertContains(response, 'value="taken_name"')
        self.assertContains(response, 'value="TAKEN@example.com"')
        messages = [str(m) for m in get_messages(response.wsgi_request)]
        self.assertIn("Please correct the errors below.", messages)

    def test_bypassed_client_checks_still_rejected(self):
        # Simulates removed HTML attributes / JS disabled: blank everything.
        response = self.client.post(self.url, {"username": "", "email": "", "role": "", "password1": "", "password2": ""})
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        for field in ["username", "email", "role", "password1", "password2"]:
            self.assertIn(field, form.errors)
        self.assertEqual(User.objects.count(), 0)

    def test_user_input_is_escaped(self):
        response = self.client.post(self.url, signup_data(username="<script>x</script>"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "<script>x</script>")
        self.assertContains(response, "&lt;script&gt;x&lt;/script&gt;")

    def test_authenticated_user_redirected_away(self):
        self.client.force_login(make_user(role="admin"))
        response = self.client.get(self.url)
        self.assertRedirects(response, ADMIN_HOME, fetch_redirect_response=False)
        response = self.client.post(self.url, signup_data())
        self.assertRedirects(response, ADMIN_HOME, fetch_redirect_response=False)
        self.assertFalse(User.objects.filter(username="reader_one").exists())


class AvailabilityEndpointTests(TestCase):
    def setUp(self):
        make_user(username="Reader_One", email="Reader@Example.com")

    def test_username_taken_ignoring_case(self):
        response = self.client.get(reverse("accounts:check_username"), {"username": "reader_ONE"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"taken": True})

    def test_username_free(self):
        response = self.client.get(reverse("accounts:check_username"), {"username": "brand_new"})
        self.assertEqual(response.json(), {"taken": False})

    def test_email_taken_ignoring_case(self):
        response = self.client.get(reverse("accounts:check_email"), {"email": "reader@example.COM"})
        self.assertEqual(response.json(), {"taken": True})

    def test_email_free(self):
        response = self.client.get(reverse("accounts:check_email"), {"email": "new@example.com"})
        self.assertEqual(response.json(), {"taken": False})

    def test_missing_or_blank_value_is_not_taken(self):
        self.assertEqual(self.client.get(reverse("accounts:check_username")).json(), {"taken": False})
        self.assertEqual(self.client.get(reverse("accounts:check_email"), {"email": "  "}).json(), {"taken": False})

    def test_response_has_only_taken_key(self):
        for name, param, value in [
            ("accounts:check_username", "username", "reader_one"),
            ("accounts:check_email", "email", "reader@example.com"),
        ]:
            data = self.client.get(reverse(name), {param: value}).json()
            self.assertEqual(list(data.keys()), ["taken"])
            self.assertIsInstance(data["taken"], bool)

    def test_post_not_allowed(self):
        self.assertEqual(self.client.post(reverse("accounts:check_username"), {"username": "x"}).status_code, 405)
        self.assertEqual(self.client.post(reverse("accounts:check_email"), {"email": "x"}).status_code, 405)


class LoginTests(TestCase):
    url = reverse("accounts:login")

    def setUp(self):
        self.user = make_user(username="plain_user", email="u@example.com", role="user")
        self.admin = make_user(username="lib_admin", email="a@example.com", role="admin")

    def test_get_renders_template(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")
        self.assertIsInstance(response.context["form"], LoginForm)
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertNotContains(response, "novalidate")

    def test_user_redirected_to_catalogue(self):
        response = self.client.post(self.url, {"username": "plain_user", "password": STRONG_PASSWORD})
        self.assertRedirects(response, USER_HOME, fetch_redirect_response=False)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_admin_redirected_to_book_list(self):
        response = self.client.post(self.url, {"username": "lib_admin", "password": STRONG_PASSWORD})
        self.assertRedirects(response, ADMIN_HOME, fetch_redirect_response=False)

    def test_safe_next_is_honoured_and_unsafe_next_ignored(self):
        response = self.client.post(self.url + "?next=/my-books/", {"username": "plain_user", "password": STRONG_PASSWORD})
        self.assertRedirects(response, "/my-books/", fetch_redirect_response=False)
        self.client.logout()
        response = self.client.post(
            self.url + "?next=https://evil.example.com/", {"username": "plain_user", "password": STRONG_PASSWORD}
        )
        self.assertRedirects(response, USER_HOME, fetch_redirect_response=False)

    def test_wrong_password_and_unknown_user_give_same_generic_error(self):
        bad_password = self.client.post(self.url, {"username": "plain_user", "password": "Wrong2026Pass"})
        unknown_user = self.client.post(self.url, {"username": "nobody_here", "password": STRONG_PASSWORD})
        for response in (bad_password, unknown_user):
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context["form"].non_field_errors(), [GENERIC_LOGIN_ERROR])
            self.assertContains(response, GENERIC_LOGIN_ERROR)
            self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(bad_password, 'value="plain_user"')

    def test_inactive_user_gets_generic_error(self):
        self.user.is_active = False
        self.user.save()
        response = self.client.post(self.url, {"username": "plain_user", "password": STRONG_PASSWORD})
        self.assertEqual(response.context["form"].non_field_errors(), [GENERIC_LOGIN_ERROR])

    def test_blank_fields_rejected_on_server(self):
        response = self.client.post(self.url, {"username": "", "password": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn("username", response.context["form"].errors)
        self.assertIn("password", response.context["form"].errors)

    def test_authenticated_user_redirected_away(self):
        self.client.force_login(self.user)
        self.assertRedirects(self.client.get(self.url), USER_HOME, fetch_redirect_response=False)
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.get(self.url), ADMIN_HOME, fetch_redirect_response=False)

    def test_role_home_helper(self):
        self.assertEqual(get_role_home_url(self.user), USER_HOME)
        self.assertEqual(get_role_home_url(self.admin), ADMIN_HOME)

    @override_settings(SESSION_EXPIRE_AT_BROWSER_CLOSE=True)
    def test_session_cookie_expires_at_browser_close(self):
        response = self.client.post(self.url, {"username": "plain_user", "password": STRONG_PASSWORD})
        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        self.assertEqual(cookie["expires"], "")
        self.assertEqual(cookie["max-age"], "")
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    @override_settings(SESSION_EXPIRE_AT_BROWSER_CLOSE=True)
    def test_remember_me_keeps_session_beyond_browser_close(self):
        response = self.client.post(
            self.url,
            {"username": "plain_user", "password": STRONG_PASSWORD, "remember_me": "on"},
        )
        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        self.assertFalse(self.client.session.get_expire_at_browser_close())
        self.assertEqual(int(cookie["max-age"]), settings.SESSION_COOKIE_AGE)


class LogoutTests(TestCase):
    url = reverse("accounts:logout")

    def setUp(self):
        self.user = make_user()

    def test_get_is_not_allowed_and_keeps_session(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_post_logs_out_and_redirects_to_login(self):
        self.client.force_login(self.user)
        response = self.client.post(self.url, follow=True)
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertIn("You have been logged out.", [str(m) for m in response.context["messages"]])

    def test_post_requires_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)
        response = csrf_client.post(self.url)
        self.assertEqual(response.status_code, 403)
        self.assertIn("_auth_user_id", csrf_client.session)


class AccountStaticAndTemplateHygieneTests(TestCase):
    """Guards for the Phase 3 bans in Member 1's front-end files."""

    files = [
        Path(settings.BASE_DIR) / "static" / "js" / name
        for name in ("signup.js", "login.js", "validation.js", "password-toggle.js")
    ] + [
        Path(settings.BASE_DIR) / "templates" / "accounts" / name
        for name in ("signup.html", "login.html")
    ]

    def test_no_browser_storage_or_hardcoded_accounts(self):
        banned = [
            "getAll(",
            "getSession",
            "setSession",
            "insert(",
            "hashPassword",
            "Admin123",
            "createDefaultAdmin",
        ]
        for path in self.files:
            text = path.read_text(encoding="utf-8")
            for word in banned:
                self.assertNotIn(word, text, f"{word} found in {path.name}")
            if path.suffix == ".js":
                for storage_api in ("localStorage", "sessionStorage"):
                    self.assertNotRegex(
                        text,
                        rf"(?:window\s*\.\s*)?\b{storage_api}\s*(?:\.|\[|\s*=)",
                        f"{storage_api} access found in {path.name}",
                    )

    def test_templates_have_no_unsafe_rendering_or_inline_scripts(self):
        for path in self.files:
            if path.suffix != ".html":
                continue
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("|safe", text.replace(" ", ""))
            self.assertNotIn("novalidate", text)
            for line in text.splitlines():
                if "<script" in line:
                    self.assertIn("src=", line, f"inline script in {path.name}")

    def test_validation_uses_fetch_and_custom_validity(self):
        text = (Path(settings.BASE_DIR) / "static" / "js" / "validation.js").read_text(encoding="utf-8")
        self.assertIn("fetch(", text)
        self.assertIn("setCustomValidity", text)
        for event in ("'input'", "'change'", "'submit'"):
            self.assertIn(event, text)
