
from django.contrib import admin

from .models import Book


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "author",
        "category",
        "status",
        "borrowed_by",
        "borrow_date",
    )

    list_filter = (
        "category",
        "status",
    )

    search_fields = (
        "title",
        "author",
        "borrowed_by__username",
    )

    # Borrowing fields are managed by site views.
    readonly_fields = (
        "status",
        "borrowed_by",
        "borrow_date",
    )

    fields = (
        "title",
        "author",
        "category",
        "description",
        "status",
        "borrowed_by",
        "borrow_date",
    )
