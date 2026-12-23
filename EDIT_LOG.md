# Edit Log

Tracks all changes and additions made on branch `feat/phase3-completion`.

| # | Change | Purpose | Location | Member |
|---|---|---|---|---|
| 1 | Added `EDIT_LOG.md` | Track every change, its purpose, location, and owner continuously | `EDIT_LOG.md` | Workflow / General |
| 2 | Translated `EDIT_LOG.md` to English | Keep all documentation and project work in English | `EDIT_LOG.md` | Workflow / General |
| 3 | Added `library/tests_user.py` (24 tests) | Cover user access control, 403/404 handling, combined search filters, race-safe borrow, borrower-only return, my books, CSRF/POST rules, and template hygiene | `library/tests_user.py` | Member 3 |
| 4 | Removed 6 unused legacy Phase 2 JS files | Retire dead client-side storage/session scripts (`getSession`, `getAll`, `getById`, `insert`, `update`, `remove`, `.html` links) per Phase 3 rules | `static/js/add-edit-book.js`, `admin-dashboard.js`, `book-details.js`, `catalogue.js`, `home.js`, `my-borrowed-books.js` | Member 5 |
| 5 | Added `static/js/book-form.js` and loaded it with `validation.js` in `book_form.html` | Run client-side validation (`setCustomValidity` on `input`, `change`, `submit`) to reject whitespace-only inputs without storing data | `static/js/book-form.js`, `templates/library/book_form.html` | Member 5 |
| 6 | Added `.errorlist`, `small` help-text, and `:user-valid`/`:user-invalid`/`:valid` styles | Match auth form error and validation feedback styling without flagging empty fields on initial load | `static/css/8-add-edit-book.css` | Member 5 |
| 7 | Handled `form.errors` in catalogue empty state | Show "Fix the search filters above and search again." instead of "The library is empty." on invalid GET search filters | `templates/library/book_list.html` | Member 5 |
| 8 | Fixed extra leading space on `library.urls` include | Minor code formatting cleanup | `config/urls.py` | Member 1 / General |
| 9 | Added `library/tests_integration.py` (2 tests) | End-to-end integration test covering signup, login redirects, navbar branching, admin CRUD, tampered edit POST, combined search, borrow/return rules, borrowed-book delete refusal, confirm-delete flow, POST logout, 403/404, and Django admin registration | `library/tests_integration.py` | Member 6 |
| 10 | Verified clean-copy setup, migrations, runserver, and DB persistence | Copied project without `.git`/`.venv`/`__pycache__`/`db.sqlite3`, created a fresh venv, installed `requirements.txt`, ran `migrate` + `check` + `makemigrations --check`, confirmed HTTP 200 on `/`, `/accounts/login/`, `/accounts/signup/`, `/admin/login/`, and verified persisted SQLite records across a server restart | Clean copy verification (scratch dir, removed after check) | Member 6 |
| 11 | Populated demo data in `db.sqlite3` | Added 1 superuser (`superuser`), 1 admin-role user (`admin_demo`), 2 regular users (`user_demo`, `reader_demo`), and 8 validated books across all 5 categories (6 Available, 2 Borrowed) for live demo; no passwords or seed data stored in code | `db.sqlite3` | Member 6 |
| 12 | Added `README.txt` | Document clean-copy run steps, demo logins and sample books, models/fields/constraints/`on_delete` justification, named URL inventory, client/server validation rules with exact locations, and team assumptions | `README.txt` | Member 6 |
| 13 | Updated Django time zone settings to `Africa/Cairo` while keeping `USE_TZ = True` | Ensure date and time fields are handled and displayed using Cairo local time | `config/settings.py` | General |