================================================================================
READSPACE - ONLINE LIBRARY
IS231 Web Technology | 2026-2027, 1st Semester | Phase 3 | Project 2
================================================================================

1. PROJECT OVERVIEW
--------------------------------------------------------------------------------
ReadSpace is a server-rendered Django web application backed by SQLite
(db.sqlite3). Regular users can browse, search, borrow, and return books, while
library administrators can add, edit, and delete books from the catalogue.

Technology & Constraints:
  - Backend     : Django 6.1.4 (the installed Django release used for this
                  project; note that 6.1.4 is a standard feature release, not
                  an LTS release) with its default SQLite database (db.sqlite3).
  - Dependencies: Only Django and its required runtime libraries (asgiref,
                  sqlparse, tzdata) pinned in requirements.txt. No third-party
                  Django packages (no crispy-forms, DRF, or allauth).
  - Frontend    : Plain HTML templates, custom CSS under static/css/, and
                  vanilla JavaScript under static/js/. No CSS or JS frameworks.
  - Security    : Django ORM only (no raw SQL or direct sqlite3 usage),
                  auto-escaped templates (no |safe or mark_safe), CSRF tokens
                  on all POST forms, and no localStorage/sessionStorage data.

Project Layout:
  config/       Project settings (settings.py) and root URL router (urls.py)
  accounts/     Custom User model, sign-up, login, logout, AJAX uniqueness views
  library/      Book model, forms, helpers, user views, admin views, URLs
  templates/    base.html, _navbar.html, 403.html, accounts/, and library/
  static/       Plain CSS (static/css/), images, and vanilla JS (static/js/)
  db.sqlite3    SQLite database with applied migrations and demo data


2. SETUP & RUN INSTRUCTIONS (FROM A CLEAN COPY)
--------------------------------------------------------------------------------
Prerequisites: Python 3 with venv support.

Windows (PowerShell):
  1. python -m venv .venv
  2. .\.venv\Scripts\Activate.ps1
  3. pip install -r requirements.txt
  4. python manage.py migrate
  5. python manage.py runserver

Windows (Command Prompt):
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

URLs once running:
  - Main application : http://127.0.0.1:8000/
  - Django Admin     : http://127.0.0.1:8000/admin/

Verification commands:
  - python manage.py check
  - python manage.py makemigrations --check --dry-run
  - python manage.py test


3. DEMO LOGINS & CURRENT DATABASE CONTENTS (db.sqlite3)
--------------------------------------------------------------------------------
All data lives in db.sqlite3 and is queried via the Django ORM. Passwords are
stored only as Django password hashes (never in plain text in code or DB).

3.1 Accounts currently in db.sqlite3 (6 total)
  ID  Username     Email                      Role   Staff  Super  Password
  --  -----------  -------------------------  -----  -----  -----  -------------
  1   superuser    superuser@readspace.local  admin  True   True   SuperPass123
  2   admin_demo   admin@readspace.local      admin  False  False  AdminPass123
  3   user_demo    user@readspace.local       user   False  False  UserPass123
  4   reader_demo  reader@readspace.local     user   False  False  ReaderPass123
  5   user2demo    user@mail.com              user   False  False  (not recorded*)
  6   12ahmed      12@mail.com                admin  False  False  (not recorded*)

  * Accounts 5 (user2demo) and 6 (12ahmed) were created via the sign-up flow
    during manual testing. Because passwords are never stored in plain text,
    their passwords are not known/listed here; use accounts 1-4 for demos.
  * admin_demo has role="admin" with is_staff=False and is_superuser=False,
    showing that the site's administrator role is independent of Django's
    /admin/ permissions.

3.2 Books currently in db.sqlite3 (9 total: 6 Available, 3 Borrowed)
  ID    Title                    Author               Category    Status     Borrowed By
  ----  -----------------------  -------------------  ----------  ---------  -----------
  #001  Clean Code               Robert C. Martin     Technology  Available  -
  #002  Django for Beginners     William S. Vincent   Technology  Borrowed   user_demo
  #003  Dune                     Frank Herbert        Fiction     Borrowed   user2demo
  #004  The Great Gatsby         F. Scott Fitzgerald  Fiction     Available  -
  #005  A Brief History of Time  Stephen Hawking      Science     Available  -
  #006  Cosmos                   Carl Sagan           Science     Borrowed   reader_demo
  #007  Guns, Germs, and Steel   Jared Diamond        History     Available  -
  #008  Steve Jobs               Walter Isaacson      Biography   Available  -
  #009  Book_Demo                Vini                 Biography   Available  -


4. DATABASE MODELS, FIELDS & RELATIONSHIPS
--------------------------------------------------------------------------------
4.1 accounts.User  (AUTH_USER_MODEL = "accounts.User", accounts/models.py)
  Extends django.contrib.auth.models.AbstractUser.
  - username : CharField(max_length=20, unique=True)
               Validators: MinLengthValidator(3), RegexValidator(^[A-Za-z0-9_]+$)
  - email    : EmailField(max_length=254, blank=False)
  - role     : CharField(max_length=20, choices=Role.choices, default="user")
               TextChoices Role: "user" ("User"), "admin" ("Administrator")
  - Property : is_library_admin -> True when role == "admin"
  - __str__  : "<username> (<role display>)"
  - Database constraints (Meta.constraints):
      * accounts_user_username_ci_unique : UniqueConstraint(Lower("username"))
      * accounts_user_email_ci_unique    : UniqueConstraint(Lower("email"))
      * accounts_user_role_valid         : CheckConstraint(role__in=["user", "admin"])

4.2 library.Book  (library/models.py)
  Each row represents one physical/borrowable copy. Two copies of the same
  title are stored as two separate rows with distinct system-generated IDs.
  - title       : CharField(max_length=100)
                  Validators: MinLengthValidator(2)
  - author      : CharField(max_length=100)
                  Validators: RegexValidator(^[A-Za-z .\-]+$)
  - category    : CharField(max_length=30, choices=Category.choices)
                  TextChoices Category (5): Fiction, Science, History,
                  Technology, Biography
  - description : TextField(max_length=500)
                  Validators: MinLengthValidator(20), MaxLengthValidator(500)
  - status      : CharField(max_length=20, choices=Status.choices,
                            default="Available")
                  TextChoices Status: "Available", "Borrowed"
  - borrowed_by : ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.SET_NULL,
                             null=True, blank=True,
                             related_name="borrowed_books")
  - borrow_date : DateTimeField(null=True, blank=True)
  - __str__     : "<title> - <author>"

  on_delete justification (Book.borrowed_by -> models.SET_NULL):
  - Deleting a user account in Django Admin must never delete books from the
    library's inventory (which CASCADE would do).
  - Because an available copy has no borrower, borrowed_by is nullable, making
    SET_NULL the appropriate choice to preserve book records.

4.3 Django Admin Registration (for TA inspection only)
  - accounts/admin.py : User registered with AccountUserAdmin (UserAdmin
                        subclass exposing role, email, and flags).
  - library/admin.py  : Book registered with BookAdmin; server-managed fields
                        (status, borrowed_by, borrow_date) are readonly_fields.


5. URL MAP
--------------------------------------------------------------------------------
All record IDs are passed in URL path segments (<int:pk>), never in query
strings. All template links use {% url %}.

  URL Path                       URL Name                 Methods    Allowed Roles
  -----------------------------  -----------------------  ---------  ---------------------
  /admin/                        (Django built-in)        GET, POST  Staff / Superuser
  /accounts/signup/              accounts:signup          GET, POST  Guest (redirects if logged in)
  /accounts/login/               accounts:login           GET, POST  Guest (redirects if logged in)
  /accounts/logout/              accounts:logout          POST       Authenticated (CSRF)
  /accounts/check-username/      accounts:check_username  GET (JSON) Public (returns {"taken": bool})
  /accounts/check-email/         accounts:check_email     GET (JSON) Public (returns {"taken": bool})
  /                              library:home             GET        Public (role-aware navbar)
  /books/                        library:book_list        GET        user only (403 for admin)
  /books/<int:pk>/               library:book_detail      GET        user only (403/404)
  /books/<int:pk>/borrow/        library:borrow_book      POST       user only (CSRF)
  /books/<int:pk>/return/        library:return_book      POST       user only, borrower only (CSRF)
  /my-books/                     library:my_books         GET        user only (403 for admin)
  /manage/books/                 library:admin_book_list  GET        admin only (403 for user)
  /manage/books/new/             library:book_create      GET, POST  admin only (403 for user)
  /manage/books/<int:pk>/edit/   library:book_edit        GET, POST  admin only (403/404)
  /manage/books/<int:pk>/delete/ library:book_delete      GET, POST  admin only (403/404)

View mapping:
  - accounts/views.py    : signup_view, RoleLoginView, logout_view,
                           check_username, check_email
  - library/views.py     : home, book_list, book_detail, my_books,
                           borrow_book, return_book
  - library/admin_views.py : admin_book_list, book_create, book_edit,
                             book_delete


6. VALIDATION RULES (CLIENT-SIDE & SERVER-SIDE)
--------------------------------------------------------------------------------
Every form is validated on both client and server. No template uses novalidate
or inline <script> tags. All field errors render next to their inputs via
{{ field.errors }} with entered values preserved, and all successful POST views
follow the Post/Redirect/Get (PRG) pattern with Django messages.

6.1 SignUpForm (accounts/forms.py, templates/accounts/signup.html)
  Client-side:
    - HTML5 attributes (SignUpForm.__init__):
        * username  : required, minlength=3, maxlength=20,
                      pattern="[A-Za-z0-9_]+", title
        * email     : required, type="email", maxlength=254
        * role      : required <select> with empty placeholder option ""
        * password1 : required, minlength=8,
                      pattern="(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}", title
        * password2 : required
    - JavaScript (static/js/validation.js, signup.js, password-toggle.js):
        * Debounced fetch() to accounts:check_username and accounts:check_email
          returning {"taken": true|false}, reported via setCustomValidity on
          input, change, and submit (awaiting in-flight checks on submit).
        * addPasswordMatchRule() compares password1 and password2 via
          setCustomValidity on input, change, and submit.
        * Whitespace-only text rejected via setCustomValidity.
        * Styled with :valid / :invalid in static/css/2-Authentication.css.
  Server-side:
    - username  : accounts.models.User field (max_length=20, unique=True,
                  MinLengthValidator(3), RegexValidator(^[A-Za-z0-9_]+$)),
                  SignUpForm.clean_username() (username__iexact),
                  DB UniqueConstraint on Lower("username").
    - email     : SignUpForm.email (EmailField, required=True, max_length=254),
                  SignUpForm.clean_email() (normalize + email__iexact),
                  DB UniqueConstraint on Lower("email").
    - role      : SignUpForm.role ChoiceField (only "user" / "admin"),
                  SignUpForm.clean_role(), DB CheckConstraint.
    - passwords : UserCreationForm.clean() (required + match check),
                  accounts.validators.PasswordStrengthValidator (8+ chars,
                  uppercase, lowercase, digit) plus Django's
                  UserAttributeSimilarityValidator and CommonPasswordValidator
                  in config/settings.py AUTH_PASSWORD_VALIDATORS.
    - Privilege : SignUpForm.save() enforces is_staff=False, is_superuser=False.

6.2 LoginForm (accounts/forms.py, templates/accounts/login.html)
  Client-side:
    - HTML5 attributes: username (required), password (required),
      remember_me (optional checkbox).
    - JavaScript (static/js/validation.js, login.js, password-toggle.js):
      whitespace-only check on username via setCustomValidity.
  Server-side:
    - Subclass of django.contrib.auth.forms.AuthenticationForm.
    - Returns a single generic error ("Invalid username or password.") for both
      invalid credentials and inactive accounts without revealing which failed.

6.3 BookForm (library/forms.py, templates/library/book_form.html)
  Exposed fields ONLY: title, author, category, description.
  Server-managed fields (status, borrowed_by, borrow_date) are never in the form.
  Client-side:
    - HTML5 attributes (BookForm.Meta.widgets):
        * title       : required, minlength=2, maxlength=100
        * author      : required, maxlength=100, pattern="[A-Za-z .\-]+", title
                        (hyphen escaped for modern browser RegExp `v` flag)
        * category    : required <select> with empty placeholder option ""
        * description : required <textarea>, minlength=20, maxlength=500
    - JavaScript (static/js/validation.js, book-form.js):
        * Whitespace-only rejection via setCustomValidity on input/change/submit.
        * Styled with :user-valid / :user-invalid / :valid in
          static/css/8-add-edit-book.css.
  Server-side:
    - title       : library.models.Book field (max_length=100, MinLengthValidator(2))
    - author      : library.models.Book field (max_length=100,
                    RegexValidator(^[A-Za-z .\-]+$))
    - category    : library.models.Book field (Category.choices, required)
    - description : library.models.Book field (TextField, max_length=500,
                    MinLengthValidator(20), MaxLengthValidator(500))
    - Create view : library.admin_views.book_create explicitly sets
                    status="Available", borrowed_by=None, borrow_date=None.
    - Edit view   : library.admin_views.book_edit saves with
                    update_fields=["title", "author", "category", "description"]
                    so tampered POST data or concurrent borrows cannot corrupt
                    status, borrowed_by, or borrow_date.

6.4 BookSearchForm (library/forms.py; used on /books/ and /manage/books/)
  - title    : CharField(required=False, max_length=100) -> title__icontains
  - author   : CharField(required=False, max_length=100) -> author__icontains
  - category : ChoiceField(required=False, choices=Category.choices + "")
               -> exact match
  - Server-side: validated in library/helpers.py search_books(form). Filters
    chain with AND; invalid input returns an empty queryset and shows field
    errors. Results preserve entered values, show total count, an empty-state
    message, and a Clear Filters link.

6.5 Action Views (library/views.py, library/admin_views.py, accounts/views.py)
  - borrow_book : POST + CSRF + @user_required + get_object_or_404.
                  Uses one atomic conditional update:
                  Book.objects.filter(pk=pk, status="Available").update(...)
                  If 0 rows are updated, reports that the book is already
                  borrowed (prevents concurrent double-borrow).
  - return_book : POST + CSRF + @user_required + get_object_or_404.
                  Uses one conditional update restricted to the current
                  borrower:
                  Book.objects.filter(pk=pk, borrowed_by=request.user,
                                      status="Borrowed").update(...)
                  Resets status="Available", borrowed_by=None, borrow_date=None.
  - book_delete : @library_admin_required + get_object_or_404.
                  Refuses Borrowed books on both GET and POST with an error
                  message and no confirmation page. For Available books, GET
                  renders templates/library/book_delete_confirm.html (naming
                  the book and warning the delete is permanent and cannot be
                  undone), and POST runs a conditional DELETE on
                  filter(pk=pk, status="Available").
  - logout_view : POST only (@require_POST) + CSRF; logs out and redirects to
                  accounts:login.


7. ASSUMPTIONS & DESIGN NOTES
--------------------------------------------------------------------------------
1. Admin role vs. Django staff/superuser:
   User.role == "admin" grants access to pages 7 and 8 (/manage/books/...) only
   and never grants is_staff or is_superuser for /admin/.
2. Shared admin catalogue:
   All users with role="admin" share one library catalogue and can add, edit,
   or delete any available book.
3. Strict role separation & custom 403 page:
   Catalogue, Book Details, Borrow, Return, and My Borrowed Books are strictly
   for role="user"; Manage Books pages are strictly for role="admin". Guests
   are redirected to login; wrong-role users receive HTTP 403 rendered with
   templates/403.html (matching the site layout).
4. One Book row per borrowable copy:
   Two copies of the same title are stored as two rows; duplicate titles are
   intentionally allowed.
5. Book.borrowed_by on_delete=SET_NULL trade-off:
   Deleting a user preserves book inventory. If a user holding a borrowed book
   is deleted directly in Django Admin, borrowed_by becomes NULL while status
   remains "Borrowed" until reviewed by a superuser.
6. Atomic concurrency protection:
   Both borrow_book (conditional UPDATE) and book_delete (conditional DELETE)
   check status="Available" in the database query and inspect affected rows.
   book_edit uses update_fields so status/borrower can never be overwritten.
7. Sessions & Remember Me (optional bonus):
   SESSION_EXPIRE_AT_BROWSER_CLOSE = True matches Phase 2 sessionStorage
   behavior. Checking "Remember me" on login calls
   request.session.set_expiry(settings.SESSION_COOKIE_AGE) for that session.
8. Pagination (optional bonus):
   Catalogue and Admin Book List are paginated at 6 books per page via
   library/helpers.py paginate_queryset() and templates/library/_pagination.html,
   preserving active GET search filters across pages.
9. Retired Phase 2 files:
   storage.js, auth.js, and nav.js have been removed. static/js/ contains only
   validation.js, signup.js, login.js, book-form.js, and password-toggle.js.
10. External font fallback:
    static/css/style.css imports Lora and Nunito from Google Fonts; if the
    demo machine is offline, the browser falls back to standard serif/sans-serif
    system fonts with no functional impact.
