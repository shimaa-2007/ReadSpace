from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import BookSearchForm
from .helpers import (
    has_active_filters,
    paginate_queryset,
    search_books,
    user_required,
)
from .models import Book


def home(request):
    return render(request, "library/home.html")


@user_required
@require_GET
def book_list(request):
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
    return render(request, "library/book_list.html", context)


@user_required
@require_GET
def book_detail(request, pk):
    book = get_object_or_404(Book.objects.select_related("borrowed_by"), pk=pk)
    held_by_me = book.borrowed_by_id == request.user.pk
    context = {
        "book": book,
        "held_by_me": held_by_me,
        "can_borrow": book.status == Book.Status.AVAILABLE,
        "can_return": held_by_me and book.status == Book.Status.BORROWED,
    }
    return render(request, "library/book_detail.html", context)


@user_required
@require_GET
def my_books(request):
    books = Book.objects.filter(
        borrowed_by=request.user, status=Book.Status.BORROWED
    ).order_by("-borrow_date", "title")
    return render(request, "library/my_books.html", {"books": books})


@user_required
@require_POST
def borrow_book(request, pk):
    book = get_object_or_404(Book, pk=pk)

    changed = Book.objects.filter(pk=pk, status=Book.Status.AVAILABLE).update(
        status=Book.Status.BORROWED,
        borrowed_by=request.user,
        borrow_date=timezone.now(),
    )
    if changed:
        messages.success(request, f'You borrowed "{book.title}".')
    else:
        messages.error(request, "Sorry, this book is already borrowed.")
    return redirect("library:book_detail", pk=pk)


@user_required
@require_POST
def return_book(request, pk):
    book = get_object_or_404(Book, pk=pk)

    changed = Book.objects.filter(
        pk=pk, borrowed_by=request.user, status=Book.Status.BORROWED
    ).update(
        status=Book.Status.AVAILABLE,
        borrowed_by=None,
        borrow_date=None,
    )
    if changed:
        messages.success(request, f'You returned "{book.title}".')
    else:
        messages.error(request, "You can only return a book that you borrowed.")
    return redirect("library:my_books")
