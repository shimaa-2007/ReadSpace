"""Admin-flow tests (Member 4): role denial, add/edit, tampering and delete."""

import re
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.views import get_role_home_url

from .forms import BookForm
from .models import Book

User = get_user_model()

PASSWORD = "Shelf2026Read"

VALID_BOOK = {
    "title": "Learning Django",
    "author": "Jane Doe",
    "category": Book.Category.TECHNOLOGY,
    "description": "A practical introduction to web development with Django.",
}


def make_user(username, role, **extra):
    return User.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password=PASSWORD,
        role=role,
        **extra,
    )


def make_book(**overrides):
    return Book.objects.create(**{**VALID_BOOK, **overrides})


def message_texts(response):
    return [str(message) for message in get_messages(response.wsgi_request)]


class AdminTestCase(TestCase):
    """Shared fixtures: one admin-role account (logged in) and one reader."""

    def setUp(self):
        self.admin = make_user("admin_one", User.Role.ADMIN)
        self.reader = make_user("reader_one", User.Role.USER)
        self.client.force_login(self.admin)

    def borrowed_book(self, **overrides):
        return make_book(
            status=Book.Status.BORROWED,
            borrowed_by=self.reader,
            borrow_date=timezone.now(),
            **overrides,
        )


class UrlContractTests(AdminTestCase):
    def test_named_urls_use_path_ids(self):
        self.assertEqual(reverse("library:admin_book_list"), "/manage/books/")
        self.assertEqual(reverse("library:book_create"), "/manage/books/new/")
        self.assertEqual(reverse("library:book_edit", args=[3]), "/manage/books/3/edit/")
        self.assertEqual(reverse("library:book_delete", args=[3]), "/manage/books/3/delete/")

    def test_admin_login_redirect_points_at_admin_list(self):
        self.assertEqual(get_role_home_url(self.admin), reverse("library:admin_book_list"))


class RoleAccessTests(AdminTestCase):
    def admin_urls(self):
        book = make_book()
        return [
            reverse("library:admin_book_list"),
            reverse("library:book_create"),
            reverse("library:book_edit", args=[book.pk]),
            reverse("library:book_delete", args=[book.pk]),
        ]

    def test_guest_is_sent_to_login(self):
        guest = Client()
        for url in self.admin_urls():
            with self.subTest(url=url):
                response = guest.get(url)
                self.assertRedirects(
                    response,
                    f"{reverse('accounts:login')}?next={url}",
                    fetch_redirect_response=False,
                )

    def test_guest_post_changes_nothing(self):
        book = make_book()
        guest = Client()
        guest.post(reverse("library:book_delete", args=[book.pk]))
        guest.post(reverse("library:book_create"), VALID_BOOK)
        self.assertEqual(Book.objects.count(), 1)

    def test_user_role_gets_403_on_every_admin_page(self):
        self.client.force_login(self.reader)
        for url in self.admin_urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_user_role_cannot_post_to_admin_actions(self):
        book = make_book()
        self.client.force_login(self.reader)

        self.assertEqual(self.client.post(reverse("library:book_create"), VALID_BOOK).status_code, 403)
        self.assertEqual(
            self.client.post(
                reverse("library:book_edit", args=[book.pk]),
                {**VALID_BOOK, "title": "Hacked title"},
            ).status_code,
            403,
        )
        self.assertEqual(self.client.post(reverse("library:book_delete", args=[book.pk])).status_code, 403)

        book.refresh_from_db()
        self.assertEqual(book.title, VALID_BOOK["title"])
        self.assertEqual(Book.objects.count(), 1)

    def test_django_staff_flags_do_not_grant_the_admin_role(self):
        sneaky = make_user("staff_reader", User.Role.USER, is_staff=True, is_superuser=True)
        self.client.force_login(sneaky)
        self.assertEqual(self.client.get(reverse("library:admin_book_list")).status_code, 403)

    def test_admin_role_works_without_staff_flags(self):
        self.assertFalse(self.admin.is_staff)
        self.assertFalse(self.admin.is_superuser)
        self.assertEqual(self.client.get(reverse("library:admin_book_list")).status_code, 200)

    def test_role_is_checked_before_the_id_is_looked_up(self):
        self.client.force_login(self.reader)
        response = self.client.get(reverse("library:book_edit", args=[99999]))
        self.assertEqual(response.status_code, 403)


class AdminBookListTests(AdminTestCase):
    def test_lists_every_book_with_status_and_borrower(self):
        available = make_book(title="Available Copy")
        borrowed = self.borrowed_book(title="Borrowed Copy")

        response = self.client.get(reverse("library:admin_book_list"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "library/admin_book_list.html")
        self.assertEqual(set(response.context["books"]), {available, borrowed})
        self.assertContains(response, "Available Copy")
        self.assertContains(response, "Borrowed Copy")
        self.assertContains(response, "reader_one")
        self.assertContains(response, reverse("library:book_create"))
        for book in (available, borrowed):
            self.assertContains(response, reverse("library:book_edit", args=[book.pk]))
            self.assertContains(response, reverse("library:book_delete", args=[book.pk]))

    def test_empty_state_when_there_are_no_books(self):
        response = self.client.get(reverse("library:admin_book_list"))

        self.assertContains(response, "0 books found")
        self.assertContains(response, "The library has no books yet.")

    def test_search_filters_combine(self):
        make_book(title="Alpha Tales", category=Book.Category.FICTION)
        make_book(title="Alpha Atoms", category=Book.Category.SCIENCE)
        make_book(title="Beta Atoms", category=Book.Category.SCIENCE)
        url = reverse("library:admin_book_list")

        response = self.client.get(url, {"title": "alpha"})
        self.assertEqual(response.context["result_count"], 2)

        response = self.client.get(url, {"title": "alpha", "category": Book.Category.SCIENCE})
        self.assertEqual([b.title for b in response.context["books"]], ["Alpha Atoms"])
        self.assertContains(response, "1 book found")

    def test_search_with_no_match_shows_clear_link(self):
        make_book()
        response = self.client.get(reverse("library:admin_book_list"), {"title": "zzz"})

        self.assertEqual(response.context["result_count"], 0)
        self.assertContains(response, "Clear the filters")

    def test_invalid_search_filter_shows_error_instead_of_books(self):
        make_book()
        response = self.client.get(reverse("library:admin_book_list"), {"category": "Bogus"})

        self.assertIn("category", response.context["form"].errors)
        self.assertEqual(response.context["result_count"], 0)

    def test_user_typed_text_is_escaped(self):
        make_book(title="<script>alert(1)</script>")
        response = self.client.get(reverse("library:admin_book_list"))

        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")

    def test_admin_list_paginates_and_preserves_filters(self):
        for idx in range(1, 9):
            make_book(title=f"Admin Book {idx:02d}", category=Book.Category.SCIENCE)

        url = reverse("library:admin_book_list")
        page1 = self.client.get(url)
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(page1.context["result_count"], 8)
        self.assertEqual(len(page1.context["books"]), 6)
        self.assertContains(page1, "?page=2")

        page2 = self.client.get(url, {"category": Book.Category.SCIENCE, "page": 2})
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page2.context["books"]), 2)
        self.assertContains(page2, "category=Science&amp;page=1")


class AddBookTests(AdminTestCase):
    def setUp(self):
        super().setUp()
        self.url = reverse("library:book_create")

    def test_get_shows_empty_form_with_csrf_and_no_forbidden_fields(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "library/book_form.html")
        self.assertIsNone(response.context["book"])
        self.assertContains(response, "csrfmiddlewaretoken")
        for name in ("status", "borrowed_by", "borrow_date"):
            self.assertNotContains(response, f'name="{name}"')

    def test_valid_post_creates_an_available_book_and_redirects(self):
        response = self.client.post(self.url, VALID_BOOK)

        self.assertRedirects(response, reverse("library:admin_book_list"))
        book = Book.objects.get()
        self.assertEqual(book.title, "Learning Django")
        self.assertEqual(book.status, Book.Status.AVAILABLE)
        self.assertIsNone(book.borrowed_by)
        self.assertIsNone(book.borrow_date)
        self.assertTrue(any("was added" in text for text in message_texts(response)))

    def test_tampered_post_cannot_set_status_or_borrower(self):
        response = self.client.post(
            self.url,
            {
                **VALID_BOOK,
                "status": Book.Status.BORROWED,
                "borrowed_by": self.reader.pk,
                "borrow_date": "2026-12-01 10:00:00",
            },
        )

        self.assertEqual(response.status_code, 302)
        book = Book.objects.get()
        self.assertEqual(book.status, Book.Status.AVAILABLE)
        self.assertIsNone(book.borrowed_by)
        self.assertIsNone(book.borrow_date)

    def test_two_copies_of_the_same_title_are_allowed(self):
        self.client.post(self.url, VALID_BOOK)
        self.client.post(self.url, VALID_BOOK)
        self.assertEqual(Book.objects.filter(title="Learning Django").count(), 2)

    def test_server_rejects_each_invalid_rule(self):
        cases = {
            "title": ["", "   ", "A", "T" * 101],
            "author": ["", "Jane123", "Jane_Doe"],
            "category": ["", "Unknown"],
            "description": ["", "too short", "D" * 501],
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value[:12]):
                    response = self.client.post(self.url, {**VALID_BOOK, field: value})

                    self.assertEqual(response.status_code, 200)
                    self.assertIn(field, response.context["form"].errors)
                    self.assertEqual(Book.objects.count(), 0)

    def test_errors_are_shown_and_typed_values_are_kept(self):
        response = self.client.post(
            self.url, {**VALID_BOOK, "title": "Kept Title", "author": "Jane123"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kept Title")
        self.assertContains(response, "errorlist")
        self.assertTrue(any("correct the errors" in t for t in message_texts(response)))

    def test_post_without_csrf_token_is_rejected(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.admin)

        response = strict.post(self.url, VALID_BOOK)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Book.objects.count(), 0)


class EditBookTests(AdminTestCase):
    def url(self, book):
        return reverse("library:book_edit", args=[book.pk])

    def test_get_is_prefilled(self):
        book = make_book()
        response = self.client.get(self.url(book))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "library/book_form.html")
        self.assertEqual(response.context["book"], book)
        self.assertEqual(response.context["form"].initial["title"], book.title)
        self.assertContains(response, 'value="Learning Django"')
        self.assertContains(response, "Jane Doe")
        for name in ("status", "borrowed_by", "borrow_date"):
            self.assertNotContains(response, f'name="{name}"')

    def test_unknown_id_is_a_404(self):
        self.assertEqual(self.client.get(reverse("library:book_edit", args=[99999])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("library:book_edit", args=[99999]), VALID_BOOK).status_code, 404
        )

    def test_valid_post_updates_the_four_fields_and_redirects(self):
        book = make_book()
        response = self.client.post(
            self.url(book),
            {
                "title": "Learning Django 2",
                "author": "John A. Smith-Jones",
                "category": Book.Category.SCIENCE,
                "description": "A completely rewritten second edition of the book.",
            },
        )

        self.assertRedirects(response, reverse("library:admin_book_list"))
        book.refresh_from_db()
        self.assertEqual(book.title, "Learning Django 2")
        self.assertEqual(book.author, "John A. Smith-Jones")
        self.assertEqual(book.category, Book.Category.SCIENCE)
        self.assertTrue(any("was updated" in text for text in message_texts(response)))

    def test_editing_a_borrowed_book_keeps_status_borrower_and_date(self):
        book = self.borrowed_book()
        borrow_date = book.borrow_date

        self.client.post(self.url(book), {**VALID_BOOK, "title": "Renamed While Borrowed"})

        book.refresh_from_db()
        self.assertEqual(book.title, "Renamed While Borrowed")
        self.assertEqual(book.status, Book.Status.BORROWED)
        self.assertEqual(book.borrowed_by, self.reader)
        self.assertEqual(book.borrow_date, borrow_date)

    def test_tampered_post_cannot_change_status_or_borrower(self):
        borrowed = self.borrowed_book(title="Borrowed Copy")
        available = make_book(title="Available Copy")

        self.client.post(
            self.url(borrowed),
            {**VALID_BOOK, "status": Book.Status.AVAILABLE, "borrowed_by": "", "borrow_date": ""},
        )
        self.client.post(
            self.url(available),
            {**VALID_BOOK, "status": Book.Status.BORROWED, "borrowed_by": self.reader.pk},
        )

        borrowed.refresh_from_db()
        available.refresh_from_db()
        self.assertEqual(borrowed.status, Book.Status.BORROWED)
        self.assertEqual(borrowed.borrowed_by, self.reader)
        self.assertIsNotNone(borrowed.borrow_date)
        self.assertEqual(available.status, Book.Status.AVAILABLE)
        self.assertIsNone(available.borrowed_by)
        self.assertIsNone(available.borrow_date)

    def test_invalid_post_changes_nothing_and_shows_errors(self):
        book = make_book()
        response = self.client.post(self.url(book), {**VALID_BOOK, "title": "A", "author": "Jane123"})

        self.assertEqual(response.status_code, 200)
        self.assertIn("title", response.context["form"].errors)
        self.assertIn("author", response.context["form"].errors)
        book.refresh_from_db()
        self.assertEqual(book.title, "Learning Django")
        self.assertEqual(book.author, "Jane Doe")

    def test_edit_does_not_overwrite_a_borrow_that_happens_mid_request(self):
        book = make_book()
        original_is_valid = BookForm.is_valid

        def borrow_then_validate(form):
            # Another user borrows the book after the admin's page was loaded.
            Book.objects.filter(pk=book.pk).update(
                status=Book.Status.BORROWED,
                borrowed_by=self.reader,
                borrow_date=timezone.now(),
            )
            return original_is_valid(form)

        with patch.object(BookForm, "is_valid", autospec=True, side_effect=borrow_then_validate):
            self.client.post(self.url(book), {**VALID_BOOK, "title": "Edited At The Same Time"})

        book.refresh_from_db()
        self.assertEqual(book.title, "Edited At The Same Time")
        self.assertEqual(book.status, Book.Status.BORROWED)
        self.assertEqual(book.borrowed_by, self.reader)

    def test_book_deleted_mid_request_gives_a_message_not_a_crash(self):
        book = make_book()
        original_is_valid = BookForm.is_valid

        def validate_then_delete(form):
            result = original_is_valid(form)
            Book.objects.filter(pk=book.pk).delete()
            return result

        with patch.object(BookForm, "is_valid", autospec=True, side_effect=validate_then_delete):
            response = self.client.post(self.url(book), {**VALID_BOOK, "title": "Too Late"})

        self.assertRedirects(response, reverse("library:admin_book_list"))
        self.assertIn("This book no longer exists.", message_texts(response))

    def test_post_without_csrf_token_is_rejected(self):
        book = make_book()
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.admin)

        response = strict.post(self.url(book), {**VALID_BOOK, "title": "No Token"})

        self.assertEqual(response.status_code, 403)
        book.refresh_from_db()
        self.assertEqual(book.title, "Learning Django")


class DeleteBookTests(AdminTestCase):
    def url(self, book):
        return reverse("library:book_delete", args=[book.pk])

    def test_get_on_available_book_shows_confirmation_and_deletes_nothing(self):
        book = make_book()
        response = self.client.get(self.url(book))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "library/book_delete_confirm.html")
        self.assertContains(response, "Learning Django")
        self.assertContains(response, "deleted permanently")
        self.assertContains(response, "can't be undone")
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertContains(response, reverse("library:admin_book_list"))  # Cancel
        self.assertTrue(Book.objects.filter(pk=book.pk).exists())

    def test_confirmation_page_escapes_the_title(self):
        book = make_book(title="<script>alert(1)</script>")
        response = self.client.get(self.url(book))

        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")

    def test_post_deletes_an_available_book_and_redirects(self):
        book = make_book()
        response = self.client.post(self.url(book))

        self.assertRedirects(response, reverse("library:admin_book_list"))
        self.assertFalse(Book.objects.filter(pk=book.pk).exists())
        self.assertTrue(any("deleted permanently" in text for text in message_texts(response)))

    def test_get_on_borrowed_book_is_refused_without_a_dialog(self):
        book = self.borrowed_book()
        response = self.client.get(self.url(book))

        self.assertRedirects(
            response, reverse("library:admin_book_list"), fetch_redirect_response=False
        )
        self.assertTemplateNotUsed(response, "library/book_delete_confirm.html")
        self.assertTrue(Book.objects.filter(pk=book.pk).exists())
        self.assertTrue(any("currently borrowed" in text for text in message_texts(response)))

    def test_post_on_borrowed_book_is_refused(self):
        book = self.borrowed_book()
        response = self.client.post(self.url(book))

        self.assertRedirects(
            response, reverse("library:admin_book_list"), fetch_redirect_response=False
        )
        book.refresh_from_db()
        self.assertEqual(book.status, Book.Status.BORROWED)
        self.assertEqual(book.borrowed_by, self.reader)
        self.assertTrue(any("currently borrowed" in text for text in message_texts(response)))

    def test_refusal_message_is_shown_on_the_list_page(self):
        book = self.borrowed_book(title="Held By Reader")
        response = self.client.get(self.url(book), follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "library/admin_book_list.html")
        self.assertContains(response, "currently borrowed")

    def test_book_borrowed_at_the_last_moment_is_not_deleted(self):
        book = make_book()
        stale_copy = Book.objects.get(pk=book.pk)  # still Available in memory
        Book.objects.filter(pk=book.pk).update(
            status=Book.Status.BORROWED,
            borrowed_by=self.reader,
            borrow_date=timezone.now(),
        )

        with patch("library.admin_views.get_object_or_404", return_value=stale_copy):
            response = self.client.post(self.url(book))

        self.assertRedirects(
            response, reverse("library:admin_book_list"), fetch_redirect_response=False
        )
        self.assertTrue(Book.objects.filter(pk=book.pk).exists())
        self.assertTrue(any("was just borrowed" in text for text in message_texts(response)))

    def test_unknown_id_is_a_404(self):
        url = reverse("library:book_delete", args=[99999])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_delete_methods_other_than_get_and_post_are_rejected(self):
        book = make_book()
        self.assertEqual(self.client.delete(self.url(book)).status_code, 405)
        self.assertTrue(Book.objects.filter(pk=book.pk).exists())

    def test_post_without_csrf_token_is_rejected(self):
        book = make_book()
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.admin)

        response = strict.post(self.url(book))

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Book.objects.filter(pk=book.pk).exists())


class HygieneTests(TestCase):
    """Source-level checks for the Member 4 files."""

    templates = ("admin_book_list.html", "book_form.html", "book_delete_confirm.html")

    def read(self, path):
        return Path(path).read_text(encoding="utf-8")

    def test_templates_follow_the_phase_3_rules(self):
        for name in self.templates:
            source = self.read(Path(settings.BASE_DIR) / "templates" / "library" / name)
            with self.subTest(template=name):
                self.assertIn('{% extends "base.html" %}', source)
                self.assertNotIn("|safe", source)
                self.assertNotIn("mark_safe", source)
                self.assertNotIn("novalidate", source)
                self.assertNotIn("localStorage", source)
                self.assertNotIn("sessionStorage", source)
                self.assertIsNone(re.search(r"<script(?![^>]*\bsrc=)", source), "inline script")
                self.assertIsNone(re.search(r'href="/', source), "hard-coded path")

    def test_post_forms_carry_a_csrf_token(self):
        for name in ("book_form.html", "book_delete_confirm.html"):
            source = self.read(Path(settings.BASE_DIR) / "templates" / "library" / name)
            with self.subTest(template=name):
                self.assertIn("{% csrf_token %}", source)

    def test_views_use_the_orm_only(self):
        source = self.read(Path(settings.BASE_DIR) / "library" / "admin_views.py")
        for forbidden in ("sqlite3", ".raw(", "cursor(", "mark_safe", "request.POST["):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)
