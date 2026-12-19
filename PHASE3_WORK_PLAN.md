# IS231 Web Technology — Phase 3 Work Plan

**Project 2 | Online Library | 2026–2027, 1st Semester**  
**Deadline:** Wednesday 23/12/2026, 10:00 PM  
**Scope:** Phase 3 requirements for Project 2 only. The supplied Phase 3 PDF is authoritative; this plan does not add requirements from Projects 1, 3, or 4.
**Status update:** Member 1 account work reviewed on branch `feat/member1-accounts-auth` on 2026-12-19.

## Completed Work Audit (Member 1 Baseline — Excluding Git/GitHub/PRs)

This audit describes the files present in the repository at the time of review. Git/GitHub setup, branches, commits, and PR activity are not counted as code work.

| Area | Implemented now | Still missing or incomplete |
|---|---|---|
| `config/` | `settings.py` uses SQLite at `db.sqlite3`, installs Django's built-in apps plus `accounts` and `library`, configures the top-level `templates/` directory and static files, sets `AUTH_USER_MODEL = "accounts.User"`, `SESSION_EXPIRE_AT_BROWSER_CLOSE = True`, `LOGIN_URL`, and `LOGOUT_REDIRECT_URL`, and registers the custom password-strength validator. `DEBUG = True` is set, which the PDF permits for this course. `urls.py` now includes the named account URL namespace as well as Django admin. | Project home and library routes are still missing. Confirm that pinned Django 6.1.4 is the version announced by the TA. |
| `accounts/` | `User` extends `AbstractUser`, has `user`/`admin` `TextChoices`, and `__str__`; username max/min/regex and case-insensitive username/email database constraints are implemented. `SignUpForm`, `LoginForm`, signup/login/POST logout views, role redirects, authenticated-user redirects, boolean-only username/email availability endpoints, account URL names, admin registration, and the custom password-strength validator are present. Account templates and account JS were added/refactored. Follow-up migration `0002_user_signup_rules` is applied in the current database. `accounts/tests.py` covers the requested auth/validation/endpoint cases and related template/client hygiene. | No remaining Member 1 account feature is known from the reviewed scope. The role-home destinations depend on the library URL names `library:book_list` and `library:admin_book_list`, which Members 3/4 must provide. |
| `library/` | `Book` has title (max 100, minimum 2), author (letters/spaces/dots/hyphens regex), five categories, description (max 500, minimum 20), Available/Borrowed status choices, nullable borrower/date, and `__str__`. The current borrower FK uses `SET_NULL`. An initial migration exists. | `views.py` is a stub; no `forms.py` or `urls.py`; `admin.py` does not register `Book`; `tests.py` is a stub. All catalogue, detail, admin CRUD, search, borrow, return, delete, and server-side authorization behavior is absent. The chosen borrower `on_delete` policy needs to be reviewed and justified in `README.txt`. |
| `templates/` | `base.html` loads shared CSS, includes `_navbar.html`, renders Django messages, and provides content/CSS/JS blocks. New `accounts/signup.html` and `accounts/login.html` extend the base, use named account URLs and CSRF tokens, show field errors, and load external static scripts. | The navbar still uses literal paths and does not branch by role. There are no home or library-page templates yet. |
| `static/` | Existing CSS covers home, authentication, catalogue, detail, borrowed books, admin dashboard, add/edit book, and shared styling; three image assets exist. Account `signup.js`, `login.js`, `validation.js`, and `password-toggle.js` now submit to Django, fetch username/email availability, use `setCustomValidity`, and do not read/write browser storage or create accounts. | Non-account library scripts still contain Phase 2 helper callsites such as `getSession`, `getAll`, `getById`, `insert`, `update`, and `remove`; Member 5 must replace/retire their browser-data behavior when integrating library templates. No `storage.js`, `auth.js`, or `nav.js` files are present in the current inventory. |
| `manage.py` | Django management entry point is present. | No code gap identified in this file. |
| `requirements.txt` | Pins Django 6.1.4 and its listed dependencies (`asgiref`, `sqlparse`, `tzdata`); no third-party Django app is listed. | Confirm Django pin against TA instructions before final delivery; do not add third-party Django packages. |
| `db.sqlite3` | Database file exists. `accounts.0001_initial`, `accounts.0002_user_signup_rules`, `library.0001_initial`, and Django migrations are applied after running `migrate`. ORM inspection before the account migration found 0 users, 0 superusers, and 0 books; the account tests use a separate test database. | No demo superuser, admin-role account, user-role account, or books have been added. Populate demo data through the site or Django admin after implementation; do not hard-code it. |
| `.gitignore` | Ignores virtual environments, `__pycache__`, Python bytecode, SQLite journal/WAL files, `.vscode`, and `.env`. | Retain `db.sqlite3` in the submitted project as required by the PDF; it is not ignored by the current rules. |

**Checks actually run on this branch:** `python manage.py check` passed with no issues; `python manage.py makemigrations --check --dry-run` reported no changes; `python manage.py migrate` applied `accounts.0002_user_signup_rules`; `python manage.py test accounts` passed all 52 tests. The account source search found no raw SQL/direct `sqlite3`/`mark_safe` use; the account templates have no `novalidate` or inline scripts; account JS has no browser-storage API access. The only `<script>` tags in account templates load external files. These checks do not prove a clean-copy migration or a completed Phase 3 library flow. Library JS still has legacy data/session helper callsites noted above.

## 6-Member Work Split (Fairness & Balance)

All work below is technical or a required Phase 3 deliverable. Member 1's workload includes the completed non-Git baseline above **and** new implementation/testing. Git/GitHub/PR responsibilities are excluded from all workload comparisons.

### Member 1 — Baseline + accounts/authentication (Implemented and tested)

**Baseline credit:** Take ownership of the audited existing `config/`, `accounts/`, `library/` starting point, templates, CSS/JS assets, migrations, database, and project entry/configuration work listed above. This is code/product baseline only, not repository-management work.

**Implemented on the current branch:**

- `accounts/models.py` and `accounts/migrations/0002_user_signup_rules.py` implement signup username constraints, role choices, case-insensitive username/email constraints, and the valid-role database check; the follow-up migration has been applied locally.
- `accounts/validators.py` and `config/settings.py` register the required strength validator and retain SQLite, `AUTH_USER_MODEL`, and browser-close session expiry.
- `accounts/forms.py` supplies the `UserCreationForm` subclass, server-side validators/clean hooks, role restriction, privilege-safe save, and generic-error `AuthenticationForm`.
- `accounts/views.py`, `accounts/urls.py`, and `config/urls.py` implement signup/login/POST logout, role-based redirects, authenticated-user redirects, generic login errors, and username/email availability JSON endpoints.
- `templates/accounts/signup.html` and `templates/accounts/login.html` use named URLs, CSRF tokens, field errors, and external scripts.
- Account `static/js/` performs HTML5/client validation, password comparison, fetch-based availability checks, and password visibility only; it has no account persistence/session code.
- `accounts/admin.py` registers the custom user for Django admin inspection.
- `accounts/tests.py` verifies signup field rules, allowed roles, password strength/matching/hashing, no staff/superuser escalation, case-insensitive uniqueness and AJAX results, generic login errors, redirects, authenticated-user redirects, browser-close session cookie behavior, POST-only/CSRF logout, and account template/JS hygiene.

**Verification:** `python manage.py check` passed; `makemigrations --check --dry-run` reported no changes; `migrate` applied the pending account migration; `python manage.py test accounts` passed **52 tests**. Account source/template/JS hygiene searches found no raw SQL/direct `sqlite3`, unsafe rendering, `novalidate`, inline scripts, or browser-storage access. Live browser behavior and DevTools bypass remain for the final demonstration.

**Workload balance:** This member's existing baseline is not treated as finished Phase 3 work. The additional account feature is a full model/form/view/URL/template/client-validation/test slice and is intended to make Member 1's total at least comparable to each other member's implementation plus verification scope.

### Member 2 — Book schema, forms, and Django admin

- Own `library/models.py`: finalize `Book` fields and `TextChoices`; keep title max 100/minimum 2, required author regex, at least five category choices, required description max 500/minimum 20, and status values Available/Borrowed. A new book is Available. Status, `borrowed_by`, and `borrow_date` must not be editable through `BookForm`.
- Review `borrowed_by`'s nullable FK `on_delete` behavior. The PDF requires an explicit behavior and a README justification, but does not prescribe a Project 2 value; agree one with the team and document the reason. Keep the model/view invariant that an available copy has no current borrower/date.
- Create `library/forms.py` with `BookForm` (only title, author, category, description) and a required-false `BookSearchForm` for title, author, and category. Put server validation in field declarations/validators or clean hooks and configure widget attributes to preserve the applicable Phase 2 HTML5 rules.
- Register `Book` in `library/admin.py`; Django admin is for inspection and does not replace the role-protected project admin pages.
- Add the necessary `library/migrations/` migration(s) without rewriting already-applied migrations. Ensure the database changes follow the model.
- Expand `library/tests.py` or a focused `library/tests_models_forms.py` for field limits, author validation, allowed categories/status, excluded non-user-set fields, and form errors.
- **Cross-member follow-up/check:** keep the existing custom `accounts.User` relationship via `settings.AUTH_USER_MODEL`; apply Library migrations after `accounts.0002_user_signup_rules` and rerun `makemigrations --check --dry-run` plus model/form tests. Confirm `Book` admin registration works with the custom user admin.

### Member 3 — Shared authorization/search helpers and user library flows

- Create `library/helpers.py` for shared role checks and catalogue search logic; use `login_required` plus a server-side role guard. Guests go to login; wrong-role access returns 403 or redirects with a message. Never treat hidden links/buttons as access control.
- Own the user-facing library views in `library/views.py`: catalogue, book detail, my borrowed books, borrow, and return. Use querysets and `get_object_or_404`; return only when the current request user is the borrower. Borrow must be one conditional ORM update equivalent to `Book.objects.filter(pk=pk, status='Available').update(...)`, and check the affected-row count; zero rows means already borrowed and must show a message.
- Implement three combined GET filters for title (`icontains`), author (`icontains`), and category (choice/equality) from a `BookSearchForm`; preserve values, show result count/empty state/clear link, and route shared search behavior through helpers. Do not use raw SQL or a direct `sqlite3` call.
- Own `library/urls.py` as the single owner of project library route declarations; name every route and use `<pk>` in detail/edit/delete paths. Include the admin view functions supplied by Member 4 without duplicating URL patterns.
- Ensure every personal action is POST with CSRF protection, validates the id/permission/current state server-side, changes data only after the check, then redirects with a Django message. Keep database status and borrower/date transitions consistent.
- Add user-flow tests in `library/tests_user.py` (or the agreed test module): guest/wrong-role access, unknown ids, three-filter combination, race-safe borrow result handling, borrowed-by-other return rejection, and successful return clearing borrower/date.
- **Cross-member follow-up/check:** expose the exact `library:book_list` URL name expected by Member 1's user login redirect; add `library:admin_book_list` with Member 4, then verify both redirects against real routes. Run account and library tests together after integrating the views.

### Member 4 — Admin book management

- Create `library/admin_views.py` for admin-role-only book list, add, edit, and delete-confirm/delete flows. The admin-role list includes every book, status, borrower username, and Add/Edit/Delete controls; the site's admin role is distinct from Django `is_staff`/`is_superuser`.
- Use `BookForm` from Member 2. Add/edit use the same form; the edit is prefilled and cannot change status, borrower, or borrow date, including if a client tampers with POST data. Use ORM lookups and 404 for nonexistent ids.
- For a Borrowed book, refuse deletion and show why without opening a confirmation dialog. For an Available book, show a confirmation page naming the book and warning that deletion is permanent/cannot be undone; delete only on POST after checking admin permission and current state. Redirect after successful POST with a message.
- Create `templates/library/admin_book_list.html`, `templates/library/book_form.html`, and `templates/library/book_delete_confirm.html` (coordinate the exact include/block conventions with Member 5). Include field errors, CSRF tokens, named URL reversals, messages, and no unsafe rendering of user input.
- Add admin-flow tests in `library/tests_admin.py`: role denial, create/edit, status/borrower tampering, confirmation GET vs POST, borrowed-book refusal/no dialog path, and available-book deletion.
- **Cross-member follow-up/check:** expose `library:admin_book_list` for Member 1's admin login redirect. Authorize by the Project 2 `role == 'admin'` rule, not Django `is_staff`/`is_superuser`; verify role-denial and tampered status/borrower tests after connecting the shared BookForm.

### Member 5 — Shared and user-facing templates, CSS, client behavior

- Own `templates/base.html` and `templates/_navbar.html` integration with Members 1 and 4: keep one shared base, include the navbar, branch on authentication and role, use named `{% url %}` links, and put logout in a CSRF-protected POST form. Add home template `templates/library/home.html`.
- Create user templates `templates/library/book_list.html` (catalogue/search), `book_detail.html`, and `my_books.html`. Complete all eight required pages together with Member 1's signup/login and Member 4's admin list/add-edit flows.
- Own the conversion/review of `static/js/` and `static/css/` for the library-facing interface. Refactor or retire Phase 2 scripts that load/store user or book data; Django templates render database content. Keep JS limited to Phase 2 client validation and interface behavior. No inline scripts, storage APIs, hard-coded record arrays, or client-side access decisions; do not add CSS/JavaScript frameworks.
- Keep Phase 2 client-side validation rules after checking the Phase 2 brief: use HTML5 attributes where they apply; for checks needing JS use `setCustomValidity`, input/change/submit events, and `:valid`/`:invalid` styling. Do not use `novalidate`. Ensure server-rendered errors and Django messages are styled consistently.
- Use Django autoescaping; never apply `|safe` or `mark_safe` to user-provided text. Use templates and form widgets rather than JS-generated database records.
- Validate the templates against the named URL and view contracts before merge; coordinate with Members 1–4 instead of independently editing their Python-owned files.
- **Cross-member follow-up/check:** keep the completed account pages/scripts intact while converting the remaining library JS callsites (`getSession`, `getAll`, `getById`, `insert`, `update`, `remove`) to server-rendered data and POST forms. Update the shared navbar to named URL reversals and role branches; ensure no library page uses inline scripts or storage APIs.

### Member 6 — Integration, demo data, README, cover page, and clean-copy delivery

- Own the integration checklist and end-to-end verification across the agreed view/form/template contracts. Add focused integration tests in `library/tests_integration.py` (or the agreed existing test module) and run relevant account/library tests plus Django system/migration checks.
- Verify from a clean copy using the PDF's steps: create/activate a virtual environment, install `requirements.txt`, run `python manage.py migrate`, then `python manage.py runserver`. Confirm the project can start and the database persists records after a server restart. Do not claim clean-copy verification until it has actually passed.
- Populate the required demo `db.sqlite3` only through the site or Django admin: create a demo superuser and demo role=`admin` and role=`user` accounts, and enter books needed for the live demonstration. Record the resulting demo logins in the README; do not store passwords in source code or seed/hard-code demo records in templates or JS.
- Create root `README.txt` with clean-copy run steps; demo superuser/admin/user logins; models, fields, relationships and `on_delete` justifications; named URL list; client-side and server-side validation rules and where each lives (field declaration, validator, or clean hook); and every assumption the team adds.
- Update the team cover page with student names, IDs, group number, project name, and project number. The PDF/repository does not specify a cover-page filename or format; update the team's existing cover-page source and confirm its format with the team.
- Prepare and inspect the final archive named `LeaderID_ProjectNumber_TAName_3.zip` or `.rar`. Include the required project files, `README.txt`, updated cover page, and demo `db.sqlite3`; exclude the virtual environment and all `__pycache__` directories. Verify the archive name against the actual leader ID, project number, and TA name rather than guessing those values.
- **Cross-member follow-up/check:** record Member 1's account validation and named URLs in `README.txt`; start the clean-copy verification with both account migrations, then the Library migrations. The current local DB has the account migration applied but no demo accounts/books; clean-copy startup, demo credentials, persisted demo data, final URL inventory, and archive contents are not yet verified.

### Shared acceptance rules (all six members)

- Use Django's default SQLite backend and ORM only. No raw SQL, direct `sqlite3` module, third-party Django packages, or CSS/JavaScript frameworks.
- Database-backed Django models are the source of all user/book data. No `localStorage`, `sessionStorage`, JavaScript record arrays, or hard-coded record data in HTML/code. Retire Phase 2 `storage.js`, `auth.js`, and `nav.js` if introduced from earlier work.
- Every submitted form uses a Django `Form`/`ModelForm`; nothing is saved from raw `request.POST`. Server validation is final. Show `{{ field.errors }}` beside fields, keep bound input on failure, use Django messages, and redirect after successful POST.
- Every POST form/action includes CSRF protection. Every URL is named; use `{% url %}` in templates and put ids in path segments (`<pk>`), not query strings.
- Do not use `|safe` or `mark_safe` for user input. Do not grant self-registered accounts Django staff/superuser privileges.

## Cross-Member Dependency & Integration Order

### Contracts to agree first

1. **Member 1 + Member 2:** Confirm custom user role values (`user`, `admin`), public model names/field names, case-insensitive username/email handling, and `Book.borrowed_by` `on_delete` choice before generating follow-up migrations. Member 2 documents the selected FK behavior; Member 1 owns the user migration, Member 2 owns the book migration.
2. **Members 1 + 3 + 4:** Agree names and behavior of role helpers and URL names, including the account routes, AJAX availability routes, user library routes, and admin routes. Member 3 is the sole owner of `library/urls.py`; Member 4 exports admin view callables; Member 1 owns account URLs.
3. **Members 2 + 3 + 4:** Agree `BookForm`/`BookSearchForm` class names and exposed fields. Admin views must use the shared BookForm; catalogue view must validate GET search through BookSearchForm. Status/borrower/date remain out of BookForm.
4. **Members 3 + 4 + 5:** Agree template names and context keys before the user/admin views are completed. Establish shared base blocks, messages/error markup, URL names, list/detail context, and delete-confirm state so templates do not encode authorization or database state.
5. **Members 1 + 5:** Agree which existing account/library JS files are retained or replaced. Signup username/email availability must call Member 1's boolean-only endpoints; all data rendering and permission decisions stay server-side.
6. **Members 1–5 + Member 6:** Freeze models, routes, forms, and template context contracts before integration testing, demo data entry, README URL inventory, and archive creation. Re-run migrations and checks after any later schema edits.

### Recommended integration order

1. Lock User/Book fields, role values, borrower deletion behavior, route names, and form/view contracts.
2. Finish model changes and migrations; Member 1 and Member 2 run `makemigrations --check --dry-run` and confirm migration application on a disposable/clean copy.
3. Implement account forms/views/URLs and shared role helpers; implement the Book/Search forms and named URL declarations.
4. Implement user-facing catalogue/detail/borrow/return and admin CRUD views with server-side permissions, actions, and PRG.
5. Complete base/navbar and all eight templates, loading static CSS/JS; remove browser storage/data/session code and replace uniqueness checks with the AJAX endpoints.
6. Run account, form/model, role/access, borrow/return/delete, search, and integration tests; fix mismatches at the owning file boundary.
7. Member 6 performs the clean-copy run, enters demo records, finalizes README/cover page, and produces/inspects the archive.

### Live-demo verification checklist (matches the PDF)

- [ ] Run from a clean copy; install requirements, run `python manage.py migrate`, then start the server.
- [ ] Register one admin-role account and one user-role account; log in and confirm role-specific destinations.
- [ ] Add books; restart the server and show the records persisted.
- [ ] Edit a book and show status/borrower cannot be changed through the edit form.
- [ ] Delete an Available book: cancel once, then confirm. Attempt Borrowed-book deletion and show refusal/message without a dialog.
- [ ] Search with two catalogue filters together; show result count, retained values, empty state/clear behavior as applicable.
- [ ] Borrow an Available copy, show it in My Borrowed Books, and return it as the borrower. Confirm another user cannot return it.
- [ ] Show client-side validation messages, then bypass attributes/disable JS and submit invalid data; show server-side rejection and field errors.
- [ ] Log out through POST and show the navbar changes.
- [ ] Try an admin page as a regular user and show server-side denial; try an unknown `<pk>` and show a 404 where applicable.
- [ ] Show the same User and Book tables in Django admin.

## PDF Mismatches / Risks Found in Repo

- **Core pages and server behavior are not implemented:** only Django admin is routed; the eight project pages, account views, library views, forms, named URLs, role guards, server-side actions, and their templates are missing. Current app `views.py` and `tests.py` files are stubs.
- **Existing `Book` model is a partial match, not a finished feature:** its listed fields, five categories, status choices, validators, and `__str__` are present. It still needs final `on_delete` decision/documentation, a migration if changed, registration in Django admin, forms, views, and tests.
- **Existing `User` model is a partial match:** role choices/default and `__str__` exist, but required signup rules, password strength, case-insensitive uniqueness, signup-safe privilege handling, forms, views, route wiring, and admin registration are missing.
- **Legacy browser behavior conflicts with Phase 3:** JS files still expect client-side data/session helper functions and old HTML-page URLs; those helpers are not in the current inventory. Signup creates a hard-coded admin and inserts users client-side. Client uniqueness checks read browser data instead of calling Django. These flows must be replaced, not simply loaded into new templates.
- **Templates are incomplete:** the base already includes navbar/messages and POST CSRF markup, but navbar URLs are literal paths and no page templates exist beyond `base.html` and `_navbar.html`. The required `{% url %}` usage, page-level forms/errors, and role-aware links remain to be implemented.
- **Database/demo readiness:** `db.sqlite3` exists and the current migrations are applied; model/migration dry-run reports no drift. ORM inspection found no users/books and no superuser. The required demo data is absent. Clean-copy installation/migration/run has not yet been verified.
- **Deliverables absent:** no root `README.txt` or cover page was present in the audited file inventory. The archive and its required name/content remain to be produced.
- **Version check:** `requirements.txt` pins Django 6.1.4. The PDF says to use the version announced by the TA; that announcement was not available in the repository, so confirm before finalizing dependencies.
- **No unsafe rendering was found in the inspected source search:** still enforce Django autoescaping and prohibit `|safe`/`mark_safe` on user-entered content during implementation and review.
