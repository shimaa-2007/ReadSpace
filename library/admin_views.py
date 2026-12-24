"""Admin-role book management (pages 7 and 8 of Project 2, plus delete).

Rules every view here follows:

* Access is enforced on the server with ``library_admin_required`` (login +
  ``request.user.role == "admin"``). The site's admin role is separate from
  Django's ``is_staff`` / ``is_superuser``. A guest is sent to login and a
  user with the wrong role gets a 403.
* Add and edit use the shared ``BookForm``. It contains only title, author,
  category and description, so a tampered POST that includes ``status``,
  ``borrowed_by`` or ``borrow_date`` has no effect.
* Delete is a confirmation page (GET) followed by a POST. A GET never deletes.
  A Borrowed book is refused with a message and no confirmation page.
* Every successful POST redirects (post/redirect/get) with a Django message.
"""

from django.contrib import messages
from django.db import DatabaseError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from .forms import BookForm, BookSearchForm
from .helpers import (
    has_active_filters,
    library_admin_required,
    paginate_queryset,
    search_books,
)
from .models import Book

# The only columns an admin edit is allowed to write. Saving with
# ``update_fields`` means an edit can never overwrite status, borrower or
# borrow date, even if another user borrows the book while the admin is
# submitting the form.
EDITABLE_FIELDS = list(BookForm.Meta.fields)


@library_admin_required
@require_GET
def admin_book_list(request):
    """Page 7: every book with its status and borrower, plus Add/Edit/Delete."""
    form = BookSearchForm(request.GET)
    books = search_books(form)
    page_obj, page_query = paginate_queryset(request, books)
    context = {
        "form": form,
        "books": page_obj,
        "page_obj": page_obj,
        "page_query": page_query,
        "result_count": books.count(),
        "has_filters": has_active_filters(form),
    }
    return render(request, "library/admin_book_list.html", context)


@library_admin_required
@require_http_methods(["GET", "POST"])
def book_create(request):
    """Page 8 (add mode)."""
    if request.method == "POST":
        form = BookForm(request.POST)
        if form.is_valid():
            book = form.save(commit=False)
            # Not form fields: the view decides them, never the browser.
            book.status = Book.Status.AVAILABLE
            book.borrowed_by = None
            book.borrow_date = None
            book.save()
            messages.success(request, f'"{book.title}" was added to the library.')
            return redirect("library:admin_book_list")
        messages.error(request, "Please correct the errors below.")
    else:
        form = BookForm()

    return render(request, "library/book_form.html", {"form": form, "book": None})


@library_admin_required
@require_http_methods(["GET", "POST"])
def book_edit(request, pk):
    """Page 8 (edit mode): same form, pre-filled, status/borrower untouched."""
    book = get_object_or_404(Book.objects.select_related("borrowed_by"), pk=pk)

    if request.method == "POST":
        form = BookForm(request.POST, instance=book)
        if form.is_valid():
            updated = form.save(commit=False)
            try:
                with transaction.atomic():
                    updated.save(update_fields=EDITABLE_FIELDS)
            except DatabaseError:
                # Django raises this when the UPDATE matched no row, i.e. the
                # book was deleted while the form was being submitted.
                if Book.objects.filter(pk=pk).exists():
                    raise
                messages.error(request, "This book no longer exists.")
                return redirect("library:admin_book_list")
            messages.success(request, f'"{updated.title}" was updated.')
            return redirect("library:admin_book_list")
        messages.error(request, "Please correct the errors below.")
    else:
        form = BookForm(instance=book)

    return render(request, "library/book_form.html", {"form": form, "book": book})


@library_admin_required
@require_http_methods(["GET", "POST"])
def book_delete(request, pk):
    """Delete flow: GET shows the confirmation page, POST deletes.

    A Borrowed book is refused on both methods, before any dialog is shown.
    """
    book = get_object_or_404(Book, pk=pk)

    if book.status == Book.Status.BORROWED:
        messages.error(
            request,
            f'"{book.title}" is currently borrowed and can\'t be deleted '
            "until it is returned.",
        )
        return redirect("library:admin_book_list")

    if request.method == "POST":
        # One conditional DELETE, like the conditional UPDATE used to borrow:
        # if somebody borrowed the book a moment ago it matches zero rows.
        deleted, _ = Book.objects.filter(
            pk=pk, status=Book.Status.AVAILABLE
        ).delete()
        if deleted:
            messages.success(
                request, f'"{book.title}" was deleted permanently.'
            )
        else:
            messages.error(
                request,
                f'"{book.title}" was just borrowed, so it was not deleted.',
            )
        return redirect("library:admin_book_list")

    return render(request, "library/book_delete_confirm.html", {"book": book})
