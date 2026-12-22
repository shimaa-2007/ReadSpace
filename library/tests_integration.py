from django.contrib import admin
from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Book


class EndToEndLibraryIntegrationTests(TestCase):
    """Integration checks matching the Phase 3 PDF live-demo flow."""

    def _signup(self, username, email, role, password="StrongPassword1"):
        return self.client.post(
            reverse("accounts:signup"),
            {
                "username": username,
                "email": email,
                "role": role,
                "password1": password,
                "password2": password,
            },
            follow=True,
        )

    def _login(self, username, password="StrongPassword1"):
        return self.client.post(
            reverse("accounts:login"),
            {"username": username, "password": password},
            follow=True,
        )

    def _logout(self):
        return self.client.post(reverse("accounts:logout"), follow=True)

    def test_full_admin_and_user_lifecycle(self):
        # 1. Guest sees login/signup links in navbar, not role links or logout.
        home = self.client.get(reverse("library:home"))
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, reverse("accounts:login"))
        self.assertContains(home, reverse("accounts:signup"))
        self.assertNotContains(home, reverse("accounts:logout"))

        # 2. Register one admin-role account and two user-role accounts.
        self.assertContains(
            self._signup("lib_admin", "admin@example.com", User.Role.ADMIN),
            "Account created for lib_admin.",
        )
        self.assertContains(
            self._signup("reader_one", "reader1@example.com", User.Role.USER),
            "Account created for reader_one.",
        )
        self.assertContains(
            self._signup("reader_two", "reader2@example.com", User.Role.USER),
            "Account created for reader_two.",
        )

        # Self-registered accounts never receive Django staff/superuser flags.
        admin_user = User.objects.get(username="lib_admin")
        self.assertFalse(admin_user.is_staff)
        self.assertFalse(admin_user.is_superuser)

        # 3. Admin logs in -> lands on admin book list, navbar shows admin links.
        login_res = self._login("lib_admin")
        self.assertRedirects(login_res, reverse("library:admin_book_list"))
        self.assertContains(login_res, reverse("library:admin_book_list"))
        self.assertContains(login_res, reverse("library:book_create"))
        self.assertContains(login_res, reverse("accounts:logout"))
        self.assertNotContains(login_res, reverse("library:my_books"))

        # 4. Admin adds two books (server rejects invalid data too).
        bad_create = self.client.post(
            reverse("library:book_create"),
            {
                "title": "X",
                "author": "Bad123",
                "category": "Unknown",
                "description": "Too short",
            },
        )
        self.assertEqual(bad_create.status_code, 200)
        self.assertEqual(Book.objects.count(), 0)
        self.assertTrue(bad_create.context["form"].errors)

        create_one = self.client.post(
            reverse("library:book_create"),
            {
                "title": "Django Unleashed",
                "author": "Andrew Pinkham",
                "category": Book.Category.TECHNOLOGY,
                "description": "A complete guide to building web applications using Django.",
            },
            follow=True,
        )
        self.assertRedirects(create_one, reverse("library:admin_book_list"))

        create_two = self.client.post(
            reverse("library:book_create"),
            {
                "title": "A Brief History of Time",
                "author": "Stephen Hawking",
                "category": Book.Category.SCIENCE,
                "description": "An accessible exploration of cosmology, space, and time.",
            },
            follow=True,
        )
        self.assertRedirects(create_two, reverse("library:admin_book_list"))

        book_one = Book.objects.get(title="Django Unleashed")
        book_two = Book.objects.get(title="A Brief History of Time")

        # 5. Admin edits book_two with tampered status/borrower fields (ignored).
        edit_res = self.client.post(
            reverse("library:book_edit", args=[book_two.pk]),
            {
                "title": "A Brief History of Time Updated",
                "author": "Stephen Hawking",
                "category": Book.Category.SCIENCE,
                "description": "An updated exploration of cosmology, space, and time.",
                "status": Book.Status.BORROWED,
                "borrowed_by": admin_user.pk,
            },
            follow=True,
        )
        self.assertRedirects(edit_res, reverse("library:admin_book_list"))
        book_two.refresh_from_db()
        self.assertEqual(book_two.title, "A Brief History of Time Updated")
        self.assertEqual(book_two.status, Book.Status.AVAILABLE)
        self.assertIsNone(book_two.borrowed_by)

        # 6. Admin logs out via POST -> navbar switches back to guest links.
        logout_res = self._logout()
        self.assertRedirects(logout_res, reverse("accounts:login"))
        self.assertNotContains(logout_res, reverse("accounts:logout"))
        self.assertContains(logout_res, reverse("accounts:signup"))

        # 7. User 1 logs in -> lands on catalogue, cannot access admin pages.
        user_login = self._login("reader_one")
        self.assertRedirects(user_login, reverse("library:book_list"))
        self.assertEqual(
            self.client.get(reverse("library:admin_book_list")).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse("library:book_detail", args=[99999])).status_code,
            404,
        )

        # 8. User 1 searches with two combined filters.
        search_res = self.client.get(
            reverse("library:book_list"),
            {"title": "django", "category": Book.Category.TECHNOLOGY},
        )
        self.assertEqual(search_res.status_code, 200)
        self.assertEqual(search_res.context["result_count"], 1)
        self.assertContains(search_res, "Django Unleashed")
        self.assertNotContains(search_res, "A Brief History of Time Updated")

        # 9. User 1 borrows book_one and sees it in My Borrowed Books.
        borrow_res = self.client.post(
            reverse("library:borrow_book", args=[book_one.pk]),
            follow=True,
        )
        self.assertRedirects(borrow_res, reverse("library:book_detail", args=[book_one.pk]))
        my_books = self.client.get(reverse("library:my_books"))
        self.assertContains(my_books, "Django Unleashed")
        self._logout()

        # 10. User 2 cannot borrow or return User 1's borrowed book.
        self._login("reader_two")
        second_borrow = self.client.post(
            reverse("library:borrow_book", args=[book_one.pk]),
            follow=True,
        )
        self.assertContains(second_borrow, "already borrowed")
        bad_return = self.client.post(
            reverse("library:return_book", args=[book_one.pk]),
            follow=True,
        )
        self.assertContains(bad_return, "You can only return a book that you borrowed.")
        self._logout()

        # 11. Admin cannot delete borrowed book_one (refused with no confirm dialog).
        self._login("lib_admin")
        refused = self.client.get(
            reverse("library:book_delete", args=[book_one.pk]),
            follow=True,
        )
        self.assertRedirects(refused, reverse("library:admin_book_list"))
        self.assertContains(refused, "currently borrowed")
        self.assertTrue(Book.objects.filter(pk=book_one.pk).exists())

        # 12. Admin opens delete confirmation for available book_two (cancel keeps it),
        #     then confirms POST deletion.
        confirm_page = self.client.get(reverse("library:book_delete", args=[book_two.pk]))
        self.assertEqual(confirm_page.status_code, 200)
        self.assertContains(confirm_page, "A Brief History of Time Updated")
        self.assertContains(confirm_page, "deleted permanently")
        self.assertTrue(Book.objects.filter(pk=book_two.pk).exists())

        delete_res = self.client.post(
            reverse("library:book_delete", args=[book_two.pk]),
            follow=True,
        )
        self.assertRedirects(delete_res, reverse("library:admin_book_list"))
        self.assertFalse(Book.objects.filter(pk=book_two.pk).exists())
        self._logout()

        # 13. User 1 returns book_one -> cleared back to Available.
        self._login("reader_one")
        return_res = self.client.post(
            reverse("library:return_book", args=[book_one.pk]),
            follow=True,
        )
        self.assertRedirects(return_res, reverse("library:my_books"))
        book_one.refresh_from_db()
        self.assertEqual(book_one.status, Book.Status.AVAILABLE)
        self.assertIsNone(book_one.borrowed_by)
        self.assertIsNone(book_one.borrow_date)

    def test_models_registered_in_django_admin(self):
        self.assertIn(User, admin.site._registry)
        self.assertIn(Book, admin.site._registry)
