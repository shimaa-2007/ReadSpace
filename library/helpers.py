from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator

from accounts.models import User

from .models import Book


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied("You do not have access to this page.")
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


user_required = role_required(User.Role.USER)
library_admin_required = role_required(User.Role.ADMIN)


def search_books(form):
    if not form.is_valid():
        return Book.objects.none()

    books = Book.objects.select_related("borrowed_by").order_by("title", "pk")
    data = form.cleaned_data
    if data.get("title"):
        books = books.filter(title__icontains=data["title"])
    if data.get("author"):
        books = books.filter(author__icontains=data["author"])
    if data.get("category"):
        books = books.filter(category=data["category"])
    return books


def has_active_filters(form):
    return form.is_valid() and any(form.cleaned_data.values())


BOOKS_PER_PAGE = 6


def paginate_queryset(request, queryset, per_page=BOOKS_PER_PAGE):
    """Return (page_obj, base_querystring) preserving active GET filters."""
    paginator = Paginator(queryset, per_page)
    page_obj = paginator.get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return page_obj, query.urlencode()