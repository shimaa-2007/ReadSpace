
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from .forms import BookForm, BookSearchForm
from .models import Book


VALID_BOOK = {
    "title": "Learning Django",
    "author": "Jane Doe",
    "category": Book.Category.TECHNOLOGY,
    "description": "A practical introduction to web development with Django.",
}


class BookModelTests(TestCase):
    def test_new_book_defaults_to_available(self):
        book = Book.objects.create(**VALID_BOOK)

        self.assertEqual(book.status, Book.Status.AVAILABLE)
        self.assertIsNone(book.borrowed_by)
        self.assertIsNone(book.borrow_date)
        self.assertEqual(str(book), "Learning Django - Jane Doe")

    def test_title_minimum_length(self):
        book = Book(**{**VALID_BOOK, "title": "A"})

        with self.assertRaises(ValidationError):
            book.full_clean()

    def test_title_maximum_length(self):
        book = Book(**{**VALID_BOOK, "title": "A" * 101})

        with self.assertRaises(ValidationError):
            book.full_clean()

    def test_valid_author(self):
        book = Book(**{
            **VALID_BOOK,
            "author": "J. K. Smith-Jones",
        })
        book.full_clean()

    def test_invalid_author(self):
        for author in ("Jane123", "Jane_Doe"):
            with self.subTest(author=author):
                book = Book(**{
                    **VALID_BOOK,
                    "author": author,
                })
                with self.assertRaises(ValidationError):
                    book.full_clean()

    def test_invalid_category(self):
        self.assertGreaterEqual(len(Book.Category.choices), 5)

        book = Book(**{
            **VALID_BOOK,
            "category": "Unknown",
        })
        with self.assertRaises(ValidationError):
            book.full_clean()

    def test_invalid_status(self):
        book = Book(**{
            **VALID_BOOK,
            "status": "Lost",
        })
        with self.assertRaises(ValidationError):
            book.full_clean()

    def test_description_minimum_length(self):
        book = Book(**{
            **VALID_BOOK,
            "description": "Short",
        })
        with self.assertRaises(ValidationError):
            book.full_clean()

    def test_description_maximum_length(self):
        book = Book(**{
            **VALID_BOOK,
            "description": "A" * 501,
        })
        with self.assertRaises(ValidationError):
            book.full_clean()

    def test_book_borrower_relationship(self):
        user = get_user_model().objects.create_user(
            username="reader1",
            email="reader1@example.com",
            password="StrongPass123",
        )

        date = timezone.now()

        book = Book.objects.create(
            **VALID_BOOK,
            status=Book.Status.BORROWED,
            borrowed_by=user,
            borrow_date=date,
        )

        book.refresh_from_db()

        self.assertEqual(book.borrowed_by, user)
        self.assertEqual(book.borrow_date, date)


class BookFormTests(TestCase):
    def test_valid_book_form(self):
        form = BookForm(data=VALID_BOOK)

        self.assertTrue(form.is_valid(), form.errors)

        book = form.save()
        self.assertEqual(book.status, Book.Status.AVAILABLE)

    def test_only_four_editable_fields(self):
        self.assertEqual(
            set(BookForm().fields),
            {"title", "author", "category", "description"},
        )

    def test_cannot_change_status_from_post(self):
        form = BookForm(data={
            **VALID_BOOK,
            "status": "Borrowed",
            "borrowed_by": "123",
            "borrow_date": "2026-12-19",
        })

        self.assertTrue(form.is_valid(), form.errors)

        book = form.save()

        self.assertEqual(book.status, Book.Status.AVAILABLE)
        self.assertIsNone(book.borrowed_by)
        self.assertIsNone(book.borrow_date)

    def test_invalid_book_form(self):
        invalid_cases = (
            {"title": "A"},
            {"title": "A" * 101},
            {"author": "Jane 123"},
            {"category": "MadeUp"},
            {"description": "Short"},
            {"description": "A" * 501},
            {"title": "   "},
        )

        for changes in invalid_cases:
            with self.subTest(changes=changes):
                form = BookForm(data={
                    **VALID_BOOK,
                    **changes,
                })
                self.assertFalse(form.is_valid())

    def test_edit_preserves_borrowing_data(self):
        user = get_user_model().objects.create_user(
            username="reader2",
            email="reader2@example.com",
            password="StrongPass123",
        )

        date = timezone.now()

        book = Book.objects.create(
            **VALID_BOOK,
            status=Book.Status.BORROWED,
            borrowed_by=user,
            borrow_date=date,
        )

        form = BookForm(
            data={
                **VALID_BOOK,
                "title": "Advanced Django",
                "status": "Available",
                "borrowed_by": "",
            },
            instance=book,
        )

        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        book.refresh_from_db()

        self.assertEqual(book.title, "Advanced Django")
        self.assertEqual(book.status, Book.Status.BORROWED)
        self.assertEqual(book.borrowed_by, user)
        self.assertEqual(book.borrow_date, date)

    def test_field_errors(self):
        form = BookForm(data={
            **VALID_BOOK,
            "title": "A",
            "author": "J4ne",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)
        self.assertIn("author", form.errors)


class BookSearchFormTests(TestCase):
    def test_empty_search_is_valid(self):
        form = BookSearchForm(data={})
        self.assertTrue(form.is_valid(), form.errors)

    def test_combined_filters(self):
        form = BookSearchForm(data={
            "title": "django",
            "author": "jane",
            "category": Book.Category.TECHNOLOGY,
        })

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["title"], "django")

    def test_invalid_search_category(self):
        form = BookSearchForm(data={
            "category": "Unknown",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("category", form.errors)

    def test_overlong_search_title(self):
        form = BookSearchForm(data={
            "title": "A" * 101,
        })

        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)


class BookAdminTests(TestCase):
    def test_book_is_registered(self):
        self.assertIn(Book, admin.site._registry)

    def test_borrow_fields_are_readonly(self):
        registered = admin.site._registry[Book]

        self.assertTrue(
            {
                "status",
                "borrowed_by",
                "borrow_date",
            }.issubset(set(registered.readonly_fields))
        )
