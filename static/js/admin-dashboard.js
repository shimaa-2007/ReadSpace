document.addEventListener('DOMContentLoaded', function () {
    const session = getSession();

    if (!session || session.role !== 'admin') {
        return;
    }

    const form = document.getElementById('search-form');
    const body = document.getElementById('book-table-body');
    const count = document.getElementById('result-count');
    const message = document.getElementById('dashboard-message');
    const emptyState = document.getElementById('empty-state');
    const dialog = document.getElementById('delete-dialog');
    const dialogTitle = document.getElementById('delete-dialog-title');
    const cancelButton = document.getElementById('cancel-delete');
    const confirmButton = document.getElementById('confirm-delete');

    let pendingId = null;

    function createElement(tag, className, text) {
        const element = document.createElement(tag);
        if (className) {
            element.className = className;
        }
        if (text !== undefined) {
            element.textContent = text;
        }
        return element;
    }

    function isAdmin() {
        const current = getSession();
        return !!current && current.role === 'admin';
    }

    function isBorrowed(book) {
        return book.status === 'Borrowed';
    }

    function borrowerName(book) {
        if (!isBorrowed(book)) {
            return '-';
        }
        const user = getById('users', book.borrowedBy);
        return user ? user.username : '-';
    }

    function showMessage(text) {
        message.textContent = text;
        message.hidden = false;
    }

    function hideMessage() {
        message.textContent = '';
        message.hidden = true;
    }

    function createRow(book) {
        const row = document.createElement('tr');

        row.appendChild(createElement('td', '', '#' + String(book.id).padStart(3, '0')));
        row.appendChild(createElement('td', '', book.title));
        row.appendChild(createElement('td', '', book.author));
        row.appendChild(createElement('td', '', book.category));
        row.appendChild(createElement('td', 'book-description', book.description || ''));

        const statusCell = document.createElement('td');
        const statusText = isBorrowed(book) ? 'borrowed' : 'available';
        statusCell.appendChild(createElement('span', 'status ' + statusText, statusText));
        row.appendChild(statusCell);

        row.appendChild(createElement('td', '', borrowerName(book)));

        const actions = createElement('td', 'book-actions');
        const edit = createElement('a', '', 'edit');
        edit.href = '8-add-edit-book.html?id=' + encodeURIComponent(book.id);

        const remove = createElement('button', 'delete-action', 'delete');
        remove.type = 'button';
        remove.addEventListener('click', function () {
            requestDelete(book.id);
        });

        actions.appendChild(edit);
        actions.appendChild(remove);
        row.appendChild(actions);

        return row;
    }

    function renderBooks(books) {
        body.textContent = '';

        books.forEach(function (book) {
            body.appendChild(createRow(book));
        });

        count.textContent = books.length + (books.length === 1 ? ' book found' : ' books found');

        emptyState.hidden = books.length !== 0;

    }

    function searchBooks() {
        const title = form.elements.title.value;
        const author = form.elements.author.value;
        const category = form.elements.category.value;

        const results = find('books', function (book) {
            return matchesSearch(book.title, title) &&
                   matchesSearch(book.author, author) &&
                   (category === 'all' || normalizeText(book.category) === normalizeText(category));
        });

        renderBooks(results);
    }

    function requestDelete(id) {
        if (!isAdmin()) {
            return;
        }

        hideMessage();

        const book = getById('books', id);

        if (!book) {
            searchBooks();
            return;
        }

        if (isBorrowed(book)) {
            showMessage('"' + book.title + '" is currently borrowed and can\'t be deleted. it can be deleted after it is returned.');
            return;
        }

        pendingId = book.id;
        dialogTitle.textContent = 'delete the book ' + book.title + '?';
        dialog.showModal();
    }

    function closeDialog() {
        pendingId = null;
        if (dialog.open) {
            dialog.close();
        }
    }

    cancelButton.addEventListener('click', closeDialog);

    dialog.addEventListener('cancel', function () {
        pendingId = null;
    });

    confirmButton.addEventListener('click', function () {
        const id = pendingId;
        closeDialog();

        if (id === null || !isAdmin()) {
            return;
        }

        remove('books', id);
        searchBooks();
    });

    form.addEventListener('submit', function (event) {
        event.preventDefault();
        hideMessage();
        searchBooks();
    });

    form.addEventListener('reset', function (event) {
        event.preventDefault();
        form.elements.title.value = '';
        form.elements.author.value = '';
        form.elements.category.value = 'all';
        hideMessage();
        searchBooks();
    });

    window.addEventListener('storage', searchBooks);
    window.addEventListener('pageshow', searchBooks);

    searchBooks();
});
