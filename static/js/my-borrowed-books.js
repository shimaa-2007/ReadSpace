        document.addEventListener('DOMContentLoaded', function () {

        const session = getSession();
        if (!session || session.role !== 'user') return;

        const list = document.getElementById('borrowed-list');
        const count = document.getElementById('borrowed-count');
        const message = document.getElementById('message');
        const emptyState = document.getElementById('empty-state');

        const CATEGORIES = {
            fiction: ['Fiction', '📕'],
            science: ['Science', '📙'],
            technology: ['Technology', '📘'],
            'self-help': ['Self-Help', '📗'],
            history: ['History', '📚'],
            biography: ['Biography', '📖']
        };

        function el(tag, className, text) {
            const element = document.createElement(tag);
            if (className) element.className = className;
            if (text !== undefined) element.textContent = text;
            return element;
        }

        function getCategory(value) {
            const found = CATEGORIES[normalizeText(value)];
            return found ? { name: found[0], icon: found[1] }
                        : { name: String(value || ''), icon: '📖' };
        }

        function formatBookId(id) {
            return '#' + String(id).padStart(3, '0');
        }

        function formatDate(iso) {
            const date = new Date(iso);
            if (isNaN(date.getTime())) return 'Unknown date';
            return date.toLocaleDateString('en-GB', {
            day: 'numeric', month: 'short', year: 'numeric'
            });
        }

        // ---------- Messages ----------
        function clearAlert() {
            message.textContent = '';
            message.className = 'alert';
        }

        function showAlert(type, text, linkText, linkHref) {
            clearAlert();
            message.className = 'alert alert-' + type + ' show';
            message.appendChild(document.createTextNode(
            (type === 'success' ? '✅ ' : '⚠️ ') + text
            ));
            if (linkText) {
            const link = el('a', '', linkText);
            link.href = linkHref;
            message.appendChild(document.createTextNode(' '));
            message.appendChild(link);
            }
            message.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }

        // ---------- Return ----------
        function returnBook(bookId) {
            const current = getSession();
            if (!current || current.role !== 'user') return;

            const fresh = getById('books', bookId);

            // Check again at click time, and only the borrower may return
            if (!fresh || fresh.status !== 'Borrowed' ||
                Number(fresh.borrowedBy) !== current.id) {
            renderBooks();
            showAlert('error', 'This book is no longer in your borrowed list.');
            return;
            }

            update('books', fresh.id, {
            status: 'Available',
            borrowedBy: null,
            borrowDate: null
            });

            renderBooks();
            showAlert('success', '"' + fresh.title + '" returned successfully. It is now available in the',
            'catalogue', PAGE_URLS.catalogue);
        }

        // ---------- Rendering ----------
        function buildItem(book) {
            const category = getCategory(book.category);

            const item = el('li', 'borrowed-item');

            const cover = el('div', 'borrowed-cover', category.icon);
            cover.setAttribute('aria-hidden', 'true');

            const info = el('div', 'borrowed-info');
            info.appendChild(el('span', 'book-category', category.name));
            info.appendChild(el('h3', '', book.title));
            info.appendChild(el('p', 'book-author', book.author));
            info.appendChild(el('p', 'borrowed-meta',
            'Book ID: ' + formatBookId(book.id) +
            ' \u00b7 Borrowed on: ' + formatDate(book.borrowDate)));
            info.appendChild(el('span', 'status borrowed', 'Borrowed'));

            const actions = el('div', 'borrowed-actions');

            const details = el('a', 'btn btn-outline', 'View Details');
            details.href = '5-book-details.html?id=' + encodeURIComponent(book.id);

            const returnBtn = el('button', 'btn btn-primary', 'Return Book');
            returnBtn.type = 'button';
            returnBtn.addEventListener('click', function () {
            returnBook(book.id);
            });

            actions.appendChild(details);
            actions.appendChild(returnBtn);

            item.appendChild(cover);
            item.appendChild(info);
            item.appendChild(actions);
            return item;
        }

        function renderBooks() {
            // Only books currently borrowed by the logged-in user
            const books = find('books', function (book) {
            return book.status === 'Borrowed' && Number(book.borrowedBy) === session.id;
            });

            // Oldest loan first
            books.sort(function (a, b) {
            return new Date(a.borrowDate) - new Date(b.borrowDate);
            });

            list.textContent = '';
            books.forEach(function (book) {
            list.appendChild(buildItem(book));
            });

            count.textContent = '';
            count.appendChild(document.createTextNode('You have '));
            count.appendChild(el('strong', '', String(books.length)));
            count.appendChild(document.createTextNode(
            books.length === 1 ? ' borrowed book.' : ' borrowed books.'));

            emptyState.hidden = books.length !== 0;
        }

        clearAlert();
        renderBooks();

        window.addEventListener('storage', renderBooks);
        window.addEventListener('pageshow', function (event) {
            if (event.persisted) renderBooks();
        });
        });