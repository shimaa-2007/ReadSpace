    document.addEventListener('DOMContentLoaded', function () {

    // auth.js already hides the page and redirects if the role is wrong
    const session = getSession();
    if (!session || session.role !== 'user') return;

    const container = document.getElementById('book-container');
    const message = document.getElementById('message');
    const bookId = new URLSearchParams(location.search).get('id');

    // Same categories/icons used in the catalogue (+ biography from the admin form)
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

    // ---------- Actions ----------
    function borrowBook() {
        const current = getSession();
        if (!current || current.role !== 'user') return;

        // Re-read from storage: another tab may have changed the book
        const fresh = getById('books', bookId);
        if (!fresh) {
        renderBook();
        return;
        }
        if (fresh.status !== 'Available') {
        renderBook();
        showAlert('error', 'Sorry, this book has just been borrowed and is no longer available.');
        return;
        }

        update('books', fresh.id, {
        status: 'Borrowed',
        borrowedBy: current.id,
        borrowDate: new Date().toISOString()
        });

        renderBook();
        showAlert('success', 'You borrowed "' + fresh.title + '". Find it in',
        'My Borrowed Books', PAGE_URLS.borrowed);
    }

    function returnBook() {
        const current = getSession();
        if (!current || current.role !== 'user') return;

        const fresh = getById('books', bookId);
        if (!fresh) {
        renderBook();
        return;
        }

        // Only the user who borrowed the book can return it
        if (fresh.status !== 'Borrowed' || Number(fresh.borrowedBy) !== current.id) {
        renderBook();
        showAlert('error', 'You can only return a book that you have borrowed.');
        return;
        }

        update('books', fresh.id, {
        status: 'Available',
        borrowedBy: null,
        borrowDate: null
        });

        renderBook();
        showAlert('success', '"' + fresh.title + '" was returned successfully.');
    }

    // ---------- Rendering ----------
    function buildMetaItem(label, valueNode) {
        const item = el('div');
        item.appendChild(el('dt', '', label));
        const dd = el('dd');
        dd.appendChild(valueNode);
        item.appendChild(dd);
        return item;
    }

    function buildNotFound() {
        const box = el('div', 'empty-state');
        box.appendChild(el('h3', '', 'Book Not Found'));
        box.appendChild(el('p', '', 'The book you are looking for does not exist or was removed.'));
        const back = el('a', 'btn btn-primary', 'Back to Catalogue');
        back.href = PAGE_URLS.catalogue;
        box.appendChild(back);
        return box;
    }

    function buildDetails(book) {
        const category = getCategory(book.category);
        const isAvailable = book.status === 'Available';
        const heldByMe = !isAvailable && Number(book.borrowedBy) === session.id;
        const statusText = isAvailable ? 'Available' : 'Borrowed';

        const article = el('article', 'book-details');

        const cover = el('div', 'book-cover', category.icon);
        cover.setAttribute('aria-hidden', 'true');

        const content = el('div', 'details-content');
        content.appendChild(el('span', 'book-category', category.name));
        content.appendChild(el('h1', 'details-title', book.title));
        content.appendChild(el('p', 'book-author', 'by ' + book.author));

        const meta = el('dl', 'details-meta');
        meta.appendChild(buildMetaItem('Book ID', document.createTextNode(formatBookId(book.id))));
        meta.appendChild(buildMetaItem('Author', document.createTextNode(book.author)));
        meta.appendChild(buildMetaItem('Category', document.createTextNode(category.name)));
        meta.appendChild(buildMetaItem('Availability',
        el('span', 'status ' + statusText.toLowerCase(), statusText)));
        content.appendChild(meta);

        content.appendChild(el('h2', 'details-subtitle', 'Description'));
        content.appendChild(el('p', 'details-description', book.description));

        // State note
        if (heldByMe) {
        content.appendChild(el('p', 'details-description',
            'You borrowed this book on ' + formatDate(book.borrowDate) + '.'));
        } else if (!isAvailable) {
        content.appendChild(el('p', 'unavailable-note',
            'This copy is currently borrowed. Please check back later.'));
        }

        // Actions
        const actions = el('div', 'details-actions');

        if (isAvailable) {
        const borrowBtn = el('button', 'btn btn-primary', 'Borrow This Book');
        borrowBtn.type = 'button';
        borrowBtn.addEventListener('click', borrowBook);
        actions.appendChild(borrowBtn);
        } else if (heldByMe) {
        const returnBtn = el('button', 'btn btn-primary', 'Return This Book');
        returnBtn.type = 'button';
        returnBtn.addEventListener('click', returnBook);
        actions.appendChild(returnBtn);
        } else {
        const disabledBtn = el('button', 'btn btn-primary', 'Not Available');
        disabledBtn.type = 'button';
        disabledBtn.disabled = true;
        actions.appendChild(disabledBtn);
        }

        const back = el('a', 'btn btn-outline', 'Back to Catalogue');
        back.href = PAGE_URLS.catalogue;
        actions.appendChild(back);

        content.appendChild(actions);
        article.appendChild(cover);
        article.appendChild(content);
        return article;
    }

    function renderBook() {
        container.textContent = '';
        const book = bookId === null ? null : getById('books', bookId);
        container.appendChild(book ? buildDetails(book) : buildNotFound());
    }

    clearAlert();
    renderBook();

    // Keep the page in sync if another tab changes the data
    window.addEventListener('storage', renderBook);
    window.addEventListener('pageshow', function (event) {
        if (event.persisted) renderBook();
    });
    });