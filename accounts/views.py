from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import LoginView
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import LoginForm, SignUpForm
from .models import User

# Role -> (URL name owned by library/urls.py, PDF path used until it exists).
# Members 3/4 must register these names under app_name = "library".
ROLE_HOME_ROUTES = {
    User.Role.USER: ("library:book_list", "/books/"),
    User.Role.ADMIN: ("library:admin_book_list", "/manage/books/"),
}


def get_role_home_url(user):
    """Where a logged-in user lands: users -> catalogue, admins -> book list."""
    role = getattr(user, "role", User.Role.USER)
    route_name, fallback_path = ROLE_HOME_ROUTES.get(
        role, ROLE_HOME_ROUTES[User.Role.USER]
    )
    try:
        return reverse(route_name)
    except NoReverseMatch:
        return fallback_path


@require_http_methods(["GET", "POST"])
def signup_view(request):
    if request.user.is_authenticated:
        messages.info(request, "You are already logged in.")
        return redirect(get_role_home_url(request.user))

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(
                request, f"Account created for {user.username}. Please log in."
            )
            return redirect("accounts:login")
        messages.error(request, "Please correct the errors below.")
    else:
        form = SignUpForm()

    return render(request, "accounts/signup.html", {"form": form})


class RoleLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    http_method_names = ["get", "post"]

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            messages.info(request, "You are already logged in.")
            return redirect(get_role_home_url(request.user))
        return super().dispatch(request, *args, **kwargs)

    def get_default_redirect_url(self):
        # Used when there is no safe ?next= value.
        return get_role_home_url(self.request.user)

    def form_valid(self, form):
        response = super().form_valid(form)
        if form.cleaned_data.get("remember_me"):
            self.request.session.set_expiry(settings.SESSION_COOKIE_AGE)
        else:
            self.request.session.set_expiry(0)
        messages.success(self.request, f"Welcome, {form.get_user().username}!")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Login failed. Please try again.")
        return super().form_invalid(form)


@require_POST
def logout_view(request):
    """Logout only through a POST form (CSRF-checked by the middleware)."""
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("accounts:login")


def _taken_response(taken):
    return JsonResponse({"taken": bool(taken)})


@never_cache
@require_GET
def check_username(request):
    """AJAX: ?username=... -> {"taken": true|false}, ignoring case."""
    username = request.GET.get("username", "").strip()
    taken = bool(username) and User.objects.filter(username__iexact=username).exists()
    return _taken_response(taken)


@never_cache
@require_GET
def check_email(request):
    """AJAX: ?email=... -> {"taken": true|false}, ignoring case."""
    email = request.GET.get("email", "").strip()
    taken = bool(email) and User.objects.filter(email__iexact=email).exists()
    return _taken_response(taken)
