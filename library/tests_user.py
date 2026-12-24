from pathlib import Path

from django.conf import settings
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .models import Book


def make_user(username="reader", role=User.Role.USER, **extra):
    return User.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPassword1",
        role=role,
        **extra,
    )


def make_book(
    title="Clean Architecture",
    author="Robert Martin",
    category=Book.Category.TECHNOLOGY,
    description="A practical guide to software structure and design principles.",
    **extra,
):
    return Book.objects.create(
        title=title,
        author=author,
        category=category,
        description=description,
        **extra,
    )


class UserAccessControlTests(TestCase):
    def setUp(self):
        self.user = make_user("reader", role=User.Role.USER)
        self.admin = make_user("libadmin", role=User.Role.ADMIN)
        self.book = make_book()

    def test_home_accessible_to_guest_user_and_admin(self):
        url = reverse("library:home")
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.user)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_user_login_redirect_points_to_catalogue(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "reader", "password": "StrongPassword1"},
        )
        self.assertRedirects(response, reverse("library:book_list"))

    def test_guests_redirected_to_login(self):
        get_urls = [
            reverse("library:book_list"),
            reverse("library:book_detail", args=[self.book.pk]),
            reverse("library:my_books"),
        ]
        for url in get_urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("accounts:login"), response["Location"])

        post_urls = [
            reverse("library:borrow_book", args=[self.book.pk]),
            reverse("library:return_book", args=[self.book.pk]),
        ]
        for url in post_urls:
            with self.subTest(url=url):
                response = self.client.post(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("accounts:login"), response["Location"])

        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.AVAILABLE)

    def test_admin_role_denied_on_user_pages(self):
        self.client.force_login(self.admin)
        for url in (
            reverse("library:book_list"),
            reverse("library:book_detail", args=[self.book.pk]),
            reverse("library:my_books"),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

        for url in (
            reverse("library:borrow_book", args=[self.book.pk]),
            reverse("library:return_book", args=[self.book.pk]),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url).status_code, 403)

    def test_unknown_pk_returns_404(self):
        self.client.force_login(self.user)
        missing_pk = 99999
        self.assertEqual(
            self.client.get(reverse("library:book_detail", args=[missing_pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("library:borrow_book", args=[missing_pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("library:return_book", args=[missing_pk])).status_code,
            404,
        )


class CatalogueSearchTests(TestCase):
    def setUp(self):
        self.user = make_user("reader")
        self.client.force_login(self.user)
        self.django = make_book(
            title="Django for Beginners",
            author="William Vincent",
            category=Book.Category.TECHNOLOGY,
        )
        self.cosmos = make_book(
            title="Cosmos",
            author="Carl Sagan",
            category=Book.Category.SCIENCE,
            description="An exploration of the universe, science, and human curiosity.",
        )
        self.borrowed_django = make_book(
            title="Django for APIs",
            author="William Vincent",
            category=Book.Category.TECHNOLOGY,
            status=Book.Status.BORROWED,
            borrowed_by=self.user,
            borrow_date=timezone.now(),
        )

    def test_lists_all_books_with_status_and_count(self):
        response = self.client.get(reverse("library:book_list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 3)
        self.assertContains(response, "Django for Beginners")
        self.assertContains(response, "Cosmos")
        self.assertContains(response, "Available")
        self.assertContains(response, "Borrowed")

    def test_three_filters_combine_and_preserve_values(self):
        response = self.client.get(
            reverse("library:book_list"),
            {
                "title": "apis",
                "author": "vincent",
                "category": Book.Category.TECHNOLOGY,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 1)
        self.assertEqual(list(response.context["books"]), [self.borrowed_django])
        self.assertTrue(response.context["has_filters"])
        self.assertContains(response, 'value="apis"')
        self.assertContains(response, 'value="vincent"')
        self.assertContains(response, "Clear Filters")

    def test_empty_match_shows_clear_link(self):
        response = self.client.get(reverse("library:book_list"), {"title": "nonexistent"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 0)
        self.assertContains(response, "No book matches these filters.")
        self.assertContains(response, reverse("library:book_list"))

    def test_invalid_search_filter_shows_error_not_empty_library_message(self):
        response = self.client.get(reverse("library:book_list"), {"category": "Invalid"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 0)
        self.assertTrue(response.context["form"].errors)
        self.assertContains(response, "Fix the search filters above and search again.")
        self.assertNotContains(response, "The library is empty.")

    def test_empty_library_message_when_no_books_exist(self):
        Book.objects.all().delete()
        response = self.client.get(reverse("library:book_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The library is empty.")

    def test_user_text_is_escaped(self):
        make_book(title="<script>alert(1)</script>")
        response = self.client.get(reverse("library:book_list"))
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")


class BorrowAndReturnTests(TestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.bob = make_user("bob")
        self.book = make_book(title="The Pragmatic Programmer", author="Andrew Hunt")

    def test_detail_shows_borrow_button_when_available(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("library:book_detail", args=[self.book.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("library:borrow_book", args=[self.book.pk]))
        self.assertContains(response, "Borrow This Book")
        self.assertNotContains(response, "Return This Book")

    def test_borrow_requires_post(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("library:borrow_book", args=[self.book.pk]))
        self.assertEqual(response.status_code, 405)

    def test_borrow_requires_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.alice)
        response = csrf_client.post(reverse("library:borrow_book", args=[self.book.pk]))
        self.assertEqual(response.status_code, 403)
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.AVAILABLE)

    def test_borrow_available_book_updates_db_and_redirects(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("library:borrow_book", args=[self.book.pk]),
            follow=True,
        )
        self.assertRedirects(response, reverse("library:book_detail", args=[self.book.pk]))
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.BORROWED)
        self.assertEqual(self.book.borrowed_by, self.alice)
        self.assertIsNotNone(self.book.borrow_date)
        self.assertContains(response, "You borrowed")
        self.assertContains(response, "Return This Book")

    def test_second_user_cannot_borrow_already_borrowed_book(self):
        self.book.status = Book.Status.BORROWED
        self.book.borrowed_by = self.alice
        self.book.borrow_date = timezone.now()
        self.book.save()

        self.client.force_login(self.bob)
        detail = self.client.get(reverse("library:book_detail", args=[self.book.pk]))
        self.assertContains(detail, "Not Available")
        self.assertNotContains(detail, "Borrow This Book")
        self.assertNotContains(detail, "Return This Book")

        response = self.client.post(
            reverse("library:borrow_book", args=[self.book.pk]),
            follow=True,
        )
        self.assertRedirects(response, reverse("library:book_detail", args=[self.book.pk]))
        self.assertContains(response, "already borrowed")
        self.book.refresh_from_db()
        self.assertEqual(self.book.borrowed_by, self.alice)

    def test_my_books_lists_only_current_users_borrowed_books(self):
        other_book = make_book(title="Refactoring", author="Martin Fowler")
        self.book.status = Book.Status.BORROWED
        self.book.borrowed_by = self.alice
        self.book.borrow_date = timezone.now()
        self.book.save()

        other_book.status = Book.Status.BORROWED
        other_book.borrowed_by = self.bob
        other_book.borrow_date = timezone.now()
        other_book.save()

        self.client.force_login(self.alice)
        response = self.client.get(reverse("library:my_books"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.book.title)
        self.assertNotContains(response, other_book.title)
        self.assertContains(response, reverse("library:return_book", args=[self.book.pk]))

    def test_my_books_empty_state(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("library:my_books"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No Borrowed Books")

    def test_return_requires_post(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("library:return_book", args=[self.book.pk]))
        self.assertEqual(response.status_code, 405)

    def test_return_requires_csrf(self):
        self.book.status = Book.Status.BORROWED
        self.book.borrowed_by = self.alice
        self.book.borrow_date = timezone.now()
        self.book.save()

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.alice)
        response = csrf_client.post(reverse("library:return_book", args=[self.book.pk]))
        self.assertEqual(response.status_code, 403)
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.BORROWED)

    def test_other_user_cannot_return_borrowed_book(self):
        self.book.status = Book.Status.BORROWED
        self.book.borrowed_by = self.alice
        self.book.borrow_date = timezone.now()
        self.book.save()

        self.client.force_login(self.bob)
        response = self.client.post(
            reverse("library:return_book", args=[self.book.pk]),
            follow=True,
        )
        self.assertRedirects(response, reverse("library:my_books"))
        self.assertContains(response, "You can only return a book that you borrowed.")
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.BORROWED)
        self.assertEqual(self.book.borrowed_by, self.alice)

    def test_borrower_return_clears_status_borrower_and_date(self):
        self.book.status = Book.Status.BORROWED
        self.book.borrowed_by = self.alice
        self.book.borrow_date = timezone.now()
        self.book.save()

        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("library:return_book", args=[self.book.pk]),
            follow=True,
        )
        self.assertRedirects(response, reverse("library:my_books"))
        self.assertContains(response, "You returned")
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.AVAILABLE)
        self.assertIsNone(self.book.borrowed_by)
        self.assertIsNone(self.book.borrow_date)

    def test_returning_available_book_shows_error(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("library:return_book", args=[self.book.pk]),
            follow=True,
        )
        self.assertRedirects(response, reverse("library:my_books"))
        self.assertContains(response, "You can only return a book that you borrowed.")


class UserTemplateHygieneTests(TestCase):
    def test_user_templates_have_no_unsafe_patterns(self):
        base = Path(settings.BASE_DIR) / "templates" / "library"
        for name in ("home.html", "book_list.html", "book_detail.html", "my_books.html", "_pagination.html"):
            content = (base / name).read_text(encoding="utf-8")
            with self.subTest(template=name):
                self.assertNotIn("|safe", content)
                self.assertNotIn("novalidate", content.lower())
                self.assertNotIn("<script", content.lower())


class CataloguePaginationTests(TestCase):
    def setUp(self):
        self.user = make_user("reader_page")
        for idx in range(1, 9):
            make_book(
                title=f"Book {idx:02d}",
                author="Author Name",
                category=Book.Category.FICTION if idx <= 7 else Book.Category.SCIENCE,
            )
        self.client.force_login(self.user)

    def test_catalogue_paginates_and_preserves_search_filters(self):
        url = reverse("library:book_list")
        page1 = self.client.get(url)
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(page1.context["result_count"], 8)
        self.assertEqual(len(page1.context["books"]), 6)
        self.assertContains(page1, "?page=2")

        page2 = self.client.get(url, {"page": 2})
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page2.context["books"]), 2)

        filtered = self.client.get(url, {"category": Book.Category.FICTION, "page": 2})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.context["result_count"], 7)
        self.assertEqual(len(filtered.context["books"]), 1)
        self.assertContains(filtered, "category=Fiction&amp;page=1")
