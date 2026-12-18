document.addEventListener('DOMContentLoaded', function () {

    const session = getSession();

    // Allow regular users only
    if (!session || session.role !== 'user') {
        return;
    }

    const form = document.getElementById('search-form');
    const grid = document.getElementById('books-grid');
    const count = document.getElementById('result-count');
    const emptyState = document.getElementById('empty-state');
    const emptyMessage = document.getElementById('empty-message');

    // Book categories and icons
    const categories = {
        fiction: ['Fiction', '📕'],
        science: ['Science', '📙'],
        technology: ['Technology', '📘'],
        'self-help': ['Self-Help', '📗'],
        history: ['History', '📚'],
        biography: ['Biography', '📓']

    };

    // Create an HTML element
    function createElement(tag, className, text) {

        const element = document.createElement(tag);

        element.className = className;

        if (text !== undefined) {
            element.textContent = text;
        }

        return element;
    }

    // Create a card for one book
    function createBookCard(book) {

        const category = categories[normalizeText(book.category)];

        const card = createElement('article', 'book-card');

        const cover = createElement(
            'div',
            'book-cover',
            category ? category[1] : '📖'
        );

        cover.setAttribute('aria-hidden', 'true');

        const info = createElement('div', 'book-info');

        const status = book.status === 'Available'
            ? 'Available'
            : 'Borrowed';

        const details = createElement(
            'a',
            'btn btn-primary',
            'View Details'
        );

        // Link to the selected book
        details.href = '5-book-details.html?id='
            + encodeURIComponent(book.id);

        // Add book information
        info.appendChild(createElement(
            'span',
            'book-category',
            category ? category[0] : book.category
        ));

        info.appendChild(createElement(
            'h3',
            '',
            book.title
        ));

        info.appendChild(createElement(
            'p',
            'book-author',
            book.author
        ));

        info.appendChild(createElement(
            'span',
            'status ' + status.toLowerCase(),
            status
        ));

        info.appendChild(details);

        card.appendChild(cover);
        card.appendChild(info);

        return card;
    }

    // Display books in the catalogue
    function renderBooks(books, total) {

        // Remove previous results
        grid.textContent = '';

        // Display each book
        books.forEach(function (book) {
            grid.appendChild(createBookCard(book));
        });

        // Display the number of results
        count.textContent = books.length +
            (books.length === 1
                ? ' book found'
                : ' books found');

        // Show empty state if no books are found
        emptyState.hidden = books.length !== 0;

        if (total === 0) {
            emptyMessage.textContent =
                'The library is empty. Check back when books are added.';
        } else {
            emptyMessage.textContent =
                'Try searching with a different title, author, or category.';
        }
    }

    // Search and filter books
    function searchBooks() {

        const title = form.elements.title.value;
        const author = form.elements.author.value;
        const category = form.elements.category.value;

        const allBooks = getAll('books');

        const results = find('books', function (book) {

            return matchesSearch(book.title, title) &&
                   matchesSearch(book.author, author) &&
                   (
                       category === 'all' ||
                       normalizeText(book.category) ===
                       normalizeText(category)
                   );
        });

        renderBooks(results, allBooks.length);
    }

    // Search button
    form.addEventListener('submit', function (event) {

        event.preventDefault();

        searchBooks();
    });

    // Clear Filters button
    form.addEventListener('reset', function (event) {

        event.preventDefault();

        form.elements.title.value = '';
        form.elements.author.value = '';
        form.elements.category.value = 'all';

        searchBooks();
    });

    // Refresh books when storage changes
    window.addEventListener('storage', searchBooks);

    // Refresh books when returning to the page
    window.addEventListener('pageshow', searchBooks);

    // Display all books when the page loads
    searchBooks();

});