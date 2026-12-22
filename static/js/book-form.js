/*
 * Add/Edit Book page (templates/library/book_form.html).
 *
 * Client-side checks only: Django's BookForm re-checks every rule on the
 * server, and its answer is final. HTML5 attributes handle required,
 * minlength, maxlength and pattern; validation.js rejects whitespace-only
 * text via setCustomValidity on input, change and submit events.
 */
(function () {
  const form = document.querySelector('.book-form form');
  if (!form) return;

  initValidation(form);
  initSubmitValidation(form);
})();
