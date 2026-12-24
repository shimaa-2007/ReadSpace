ReadSpace - Online Library
IS231 Web Technology | 2026-2027, 1st Semester | Phase 3 | Project 2
====================================================================

ReadSpace is a server-rendered Django web application backed by SQLite
(db.sqlite3). Users can browse, search, borrow, and return books, while
library administrators can add, edit, and delete books from the catalogue.


1. HOW TO RUN FROM A CLEAN COPY
-------------------------------
Requirements:
- Python 3 (with venv support)
- No third-party Django packages or CSS/JS frameworks are used.
- Dependencies are pinned in requirements.txt (Django==6.1.4, LTS release
  announced for the course).

Windows (PowerShell):
  1. python -m venv .venv
  2. .\.venv\Scripts\Activate.ps1
  3. pip install -r requirements.txt
  4. python manage.py migrate
  5. python manage.py runserver

Windows (CMD):
  1. python -m venv .venv
  2. .venv\Scripts\activate.bat
  3. pip install -r requirements.txt
  4. python manage.py migrate
  5. python manage.py runserver

macOS / Linux:
  1. python3 -m venv .venv
  2. source .venv/bin/activate
  3. pip install -r requirements.txt
  4. python manage.py migrate
  5. python manage.py runserver

Open in browser:
  - Main site:    http://127.0.0.1:8000/
  - Django admin: http://127.0.0.1:8000/admin/

Optional verification tests:
  python manage.py check
  python manage.py makemigrations --check --dry-run
  python manage.py test


2. DEMO LOGINS & SAMPLE DATA (stored in db.sqlite3)
---------------------------------------------------
No passwords or records are hard-coded in templates, JavaScript, or Python
code. The submitted db.sqlite3 contains the following accounts and books:

Accounts:
  Role / Purpose               Username       Email                      Password
  ---------------------------  -------------  -------------------------  --------------
  Django Superuser (/admin/)   superuser      superuser@readspace.local  SuperPass123
  Library Admin (Pages 7 & 8)  admin_demo     admin@readspace.local      AdminPass123
  Regular User 1 (Pages 4-6)   user_demo      user@readspace.local       UserPass123
  Regular User 2               reader_demo    reader@readspace.local     ReaderPass123

Notes:
- admin_demo has role="admin" with is_staff=False and is_superuser=False,
  demonstrating that the site's admin role is independent of Django's
  staff/superuser flags.
- user_demo and reader_demo each have one borrowed book so both "Return"
  and "Not Available" / borrowed-delete-refusal flows can be tested right away.

Demo Books (8 total: 6 Available, 2 Borrowed across all 5 categories):
  - Clean Code              | Robert C. Martin    | Technology | Available
  - Django for Beginners    | William S. Vincent  | Technology | Borrowed (user_demo)
  - Dune                    | Frank Herbert       | Fiction    | Available
  - The Great Gatsby        | F. Scott Fitzgerald | Fiction    | Available
  - A Brief History of Time | Stephen Hawking     | Science    | Available
  - Cosmos                  | Carl Sagan          | Science    | Borrowed (reader_demo)
  - Guns, Germs, and Steel  | Jared Diamond       | History    | Available
  - Steve Jobs              | Walter Isaacson     | Biography  | Available


3. MODELS, FIELDS, RELATIONSHIPS & on_delete JUSTIFICATION
----------------------------------------------------------
Database backend: SQLite (db.sqlite3), accessed exclusively through the
Django ORM (no raw SQL or direct sqlite3 calls).

3.1 accounts.User  (AUTH_USER_MODEL = "accounts.User")
  Extends django.contrib.auth.models.AbstractUser.
  - username : CharField(max_length=20, unique=True)
               Validators: MinLengthValidator(3), RegexValidator(^[A-Za-z0-9_]+$)
  - email    : EmailField(max_length=254, blank=False)
  - role     : CharField(max_length=20, choices=Role.choices, default="user")
               Role TextChoices: "user" ("User"), "admin" ("Administrator")
  - Property : is_library_admin -> True when role == "admin"
  - __str__  : "<username> (<role display>)"
  - DB constraints (Meta.constraints):
      * accounts_user_username_ci_unique : UniqueConstraint(Lower("username"))
      * accounts_user_email_ci_unique    : UniqueConstraint(Lower("email"))
      * accounts_user_role_valid         : CheckConstraint(role__in=["user", "admin"])

3.2 library.Book
  Each row represents one physical/borrowable copy. Two copies of the same
  title are stored as two separate rows.
  - title       : CharField(max_length=100)
                  Validators: MinLengthValidator(2)
  - author      : CharField(max_length=100)
                  Validators: RegexValidator(^[A-Za-z .\-]+$)
  - category    : CharField(max_length=30, choices=Category.choices)
                  Category TextChoices: Fiction, Science, History, Technology, Biography
  - description : TextField(max_length=500)
                  Validators: MinLengthValidator(20), MaxLengthValidator(500)
  - status      : CharField(max_length=20, choices=Status.choices, default="Available")
                  Status TextChoices: "Available", "Borrowed"
  - borrowed_by : ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                             null=True, blank=True, related_name="borrowed_books")
  - borrow_date : DateTimeField(null=True, blank=True)
  - __str__     : "<title> - <author>"

  on_delete justification for Book.borrowed_by:
  - Uses models.SET_NULL so deleting a user account in Django admin never
    deletes library book records from the catalogue (which CASCADE would do).
  - Book inventory must survive account removal; the foreign key is nullable
    because an available copy has no borrower. (See Assumptions section below
    for the edge case when deleting a user who currently holds a borrowed copy.)

  Django Admin registration:
  - accounts.User is registered in accounts/admin.py (inspection only).
  - library.Book is registered in library/admin.py with status, borrowed_by,
    and borrow_date marked as readonly_fields.


4. NAMED URL INVENTORY
----------------------
Root router: config/urls.py
All IDs are passed in URL path segments (<int:pk>), never in query strings.
All template links use {% url %}.

Django Admin:
  /admin/                        | (built-in)              | Staff/Superuser | Inspection only

Accounts app (accounts/urls.py, app_name="accounts"):
  /accounts/signup/              | accounts:signup         | GET, POST | Public (redirects if logged in)
  /accounts/login/               | accounts:login          | GET, POST | Public (redirects if logged in)
  /accounts/logout/              | accounts:logout         | POST only | Authenticated (CSRF required)
  /accounts/check-username/      | accounts:check_username | GET (JSON)| Public; returns {"taken": bool}
  /accounts/check-email/         | accounts:check_email    | GET (JSON)| Public; returns {"taken": bool}

Library app (library/urls.py, app_name="library"):
  /                              | library:home            | GET       | Public (navbar branches by role)
  /books/                        | library:book_list       | GET       | user role only (403 for admin)
  /books/<int:pk>/               | library:book_detail     | GET       | user role only (403/404)
  /books/<int:pk>/borrow/        | library:borrow_book     | POST only | user role only (CSRF required)
  /books/<int:pk>/return/        | library:return_book     | POST only | user role only, borrower only
  /my-books/                     | library:my_books        | GET       | user role only (403 for admin)
  /manage/books/                 | library:admin_book_list | GET       | admin role only (403 for user)
  /manage/books/new/             | library:book_create     | GET, POST | admin role only (403 for user)
  /manage/books/<int:pk>/edit/   | library:book_edit       | GET, POST | admin role only (403/404)
  /manage/books/<int:pk>/delete/ | library:book_delete     | GET, POST | admin role only (403/404)


5. VALIDATION RULES (CLIENT-SIDE & SERVER-SIDE)
-----------------------------------------------
Every form is validated on both client and server. No template uses
novalidate, |safe, or inline <script> tags. Server validation is final.

5.1 SignUpForm (accounts/forms.py, templates/accounts/signup.html)
  Client-side (HTML5 attrs from SignUpForm.__init__ + static/js/validation.js, signup.js):
  - username : required, minlength=3, maxlength=20, pattern="[A-Za-z0-9_]+", title
               + JS fetch() to accounts:check_username via setCustomValidity
               + JS whitespace-only rejection via setCustomValidity
  - email    : required, type="email"
               + JS fetch() to accounts:check_email via setCustomValidity
  - role     : required select (empty placeholder option "")
  - password1: required, minlength=8, pattern="(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}", title
  - password2: required
               + JS addPasswordMatchRule() compares password1 and password2
                 using setCustomValidity on input, change, and submit
  Server-side:
  - username : accounts.models.User field declaration (max_length=20, unique=True),
               validators (MinLengthValidator(3), RegexValidator),
               SignUpForm.clean_username() (case-insensitive username__iexact),
               DB UniqueConstraint on Lower("username")
  - email    : SignUpForm.email field declaration (EmailField, required=True, max_length=254),
               SignUpForm.clean_email() (normalizes + case-insensitive email__iexact),
               DB UniqueConstraint on Lower("email")
  - role     : SignUpForm.role ChoiceField (only "user" and "admin"),
               SignUpForm.clean_role(), DB CheckConstraint (accounts_user_role_valid)
  - password1/password2:
               UserCreationForm.clean() (requires both and checks match),
               accounts.validators.PasswordStrengthValidator (8+ chars, upper, lower, digit),
               UserAttributeSimilarityValidator, CommonPasswordValidator
               (registered in config/settings.py AUTH_PASSWORD_VALIDATORS)
  - Privilege safety: SignUpForm.save() explicitly sets is_staff=False and
               is_superuser=False regardless of POST contents.

5.2 LoginForm (accounts/forms.py, templates/accounts/login.html)
  Client-side (HTML5 attrs + static/js/validation.js, login.js):
  - username    : required + JS whitespace-only check via setCustomValidity
  - password    : required
  - remember_me : optional checkbox (not required)
  Server-side:
  - Subclass of AuthenticationForm; returns one generic error message
    ("Invalid username or password.") for both invalid credentials and
    inactive accounts so neither field nor account existence is leaked.
  - Optional bonus: RoleLoginView.form_valid() calls
    request.session.set_expiry(settings.SESSION_COOKIE_AGE) when remember_me
    is checked, or set_expiry(0) otherwise (expiring at browser close).

5.3 BookForm (library/forms.py, templates/library/book_form.html)
  Exposed fields ONLY: title, author, category, description.
  Non-user-editable fields (status, borrowed_by, borrow_date) are excluded.
  Client-side (HTML5 attrs in BookForm.Meta.widgets + static/js/validation.js, book-form.js):
  - title       : required, minlength=2, maxlength=100 + JS whitespace-only check
  - author      : required, maxlength=100, pattern="[A-Za-z .-]+", title + JS whitespace-only check
  - category    : required select (empty placeholder option "")
  - description : required, minlength=20, maxlength=500 + JS whitespace-only check
  - CSS feedback: static/css/8-add-edit-book.css styles :user-valid, :user-invalid,
                  :valid, .errorlist, and help text.
  Server-side:
  - title       : library.models.Book field declaration (max_length=100, MinLengthValidator(2))
  - author      : library.models.Book field declaration (max_length=100, RegexValidator)
  - category    : library.models.Book field declaration (Category.choices, required)
  - description : library.models.Book field declaration (max_length=500,
                  MinLengthValidator(20), MaxLengthValidator(500))
  - Create view sets status="Available", borrowed_by=None, borrow_date=None.
  - Edit view saves with update_fields=["title", "author", "category", "description"]
    so status, borrowed_by, and borrow_date can never be changed by POST tampering
    or overwritten by a concurrent borrow.

5.4 BookSearchForm (library/forms.py, catalogue & admin book list)
  Used for GET search forms on library:book_list and library:admin_book_list.
  - title    : CharField(required=False, max_length=100) -> title__icontains
  - author   : CharField(required=False, max_length=100) -> author__icontains
  - category : ChoiceField(required=False, choices=Category.choices + "") -> exact match
  Server-side:
  - Validated in library/helpers.py search_books(form). Invalid filters return
    an empty queryset and display field errors with a prompt to fix filters.
  - Valid filters combine with AND chaining, keep entered values in the form,
    and show result count, empty-state message, and a Clear link.
  - Optional bonus: Paginated at 6 books per page via
    library.helpers.paginate_queryset() and templates/library/_pagination.html,
    preserving active GET search filters across page links.

5.5 Action Views (library/views.py, library/admin_views.py, accounts/views.py)
  - borrow_book : POST + CSRF + user role + get_object_or_404.
                  Uses one conditional ORM UPDATE:
                  Book.objects.filter(pk=pk, status="Available").update(...)
                  Zero affected rows means already borrowed (shows error message).
  - return_book : POST + CSRF + user role + get_object_or_404.
                  Uses one conditional ORM UPDATE:
                  Book.objects.filter(pk=pk, borrowed_by=request.user,
                                      status="Borrowed").update(...)
                  Clears status="Available", borrowed_by=None, borrow_date=None.
  - book_delete : admin role + get_object_or_404.
                  Borrowed books are refused on BOTH GET and POST with an error
                  message and no confirmation page.
                  Available books show a confirmation page on GET and delete on
                  POST via conditional DELETE (pk=pk, status="Available").
  - logout_view : POST only + CSRF; redirects to accounts:login.


6. ASSUMPTIONS & DESIGN DECISIONS
---------------------------------
1. Admin role vs Django admin flags:
   The site's admin role (User.role == "admin") is completely separate from
   Django's is_staff and is_superuser flags. Self-registered admins can manage
   books on /manage/books/ only and cannot open /admin/.
2. Shared admin catalogue:
   All users with role="admin" share one library catalogue and may edit or
   delete any available book.
3. Separate role access:
   Catalogue, Book Detail, Borrow, Return, and My Borrowed Books are strictly
   for role="user" (admin accounts receive HTTP 403). Manage Books pages are
   strictly for role="admin" (user accounts receive HTTP 403). Guests are
   redirected to login.
4. One row per copy:
   Two copies of the same book title are separate Book rows; duplicate titles
   are intentionally allowed.
5. Book.borrowed_by on_delete=SET_NULL:
   Deleting a user preserves book inventory. If a user who currently holds a
   borrowed book is deleted directly through Django admin, borrowed_by becomes
   NULL while status stays "Borrowed" until manually reviewed by a superuser.
6. Concurrent borrow / delete safety:
   Both borrow_book and book_delete use conditional ORM queries checking
   status="Available" and inspect the affected row count, preventing race
   conditions when two requests arrive simultaneously.
7. Session expiry:
   SESSION_EXPIRE_AT_BROWSER_CLOSE = True mirrors Phase 2 sessionStorage
   behavior by ending the session when the browser closes. Checking the
   optional "Remember me" box on login overrides this per session via
   request.session.set_expiry(settings.SESSION_COOKIE_AGE).
8. Retired Phase 2 files:
   Phase 2 storage.js, auth.js, and nav.js are not present. Unused legacy
   library JS files that referenced client-side storage helpers were removed;
   static/js/ contains only validation.js, book-form.js, signup.js, login.js,
   and password-toggle.js.
9. Login ?next= handling:
   Standard Django LoginView redirects to a safe ?next= parameter when present;
   otherwise redirects by role (user -> library:book_list, admin -> library:admin_book_list).
10. Django version:
    Pinned to Django==6.1.4 as the course-announced LTS version.
