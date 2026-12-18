document.addEventListener("DOMContentLoaded", function () {
  const session = getSession();
  if (!session || session.role !== "admin") return;

  const form = document.querySelector(".book-form form");
  const message = document.querySelector(".book-form .success");
  const idField = document.getElementById("book-id");
  const titleField = document.getElementById("title");
  const authorField = document.getElementById("author");
  const categoryField = document.getElementById("category");
  const descriptionField = document.getElementById("description");

  clearMessage(message);

  titleField.minLength = 2;
  titleField.maxLength = 100;
  authorField.pattern = "[A-Za-z .\\-]+";
  authorField.title = "Letters, spaces, dots and hyphens only.";
  descriptionField.required = true;
  descriptionField.minLength = 20;
  descriptionField.maxLength = 500;
  document.querySelector('label[for="description"]').textContent =
    "Description *";
  // categoryField.add(new Option("Biography", "biography")); // 5th category

  document.getElementById("available").closest("div").remove();

  const bookId = new URLSearchParams(location.search).get("id");
  let book = null;

  if (bookId !== null) {
    book = getById("books", bookId);
    if (!book) {
      showMessage(message, "Book not found.", "error");
      form.hidden = true;
      return;
    }
    document.querySelector("h1").textContent = "Edit Book";
    idField.value = book.id;
    titleField.value = book.title;
    authorField.value = book.author;
    categoryField.value = book.category;
    descriptionField.value = book.description;
  }

  initValidation(form);

  form.addEventListener("submit", function (event) {
    event.preventDefault();

    const current = getSession();
    if (!current || current.role !== "admin") return;

    if (!validateForm(form)) return;

    const data = {
      title: titleField.value.trim(),
      author: authorField.value.trim(),
      category: categoryField.value,
      description: descriptionField.value.trim(),
    };

    if (book) {
      update("books", book.id, data);
    } else {
      data.status = "Available";
      data.borrowedBy = null;
      data.borrowDate = null;
      insert("books", data);
    }

    showMessage(message, "Book saved successfully.", "success");
    form.querySelector('button[type="submit"]').disabled = true;

    setTimeout(function () {
      location.href = "7-admin-dashboard.html";
    }, 1000);
  });
});

// Simple click and scroll effects
document.addEventListener("DOMContentLoaded", function () {
  // Click: a button or link fades for a moment when it is clicked
  document.addEventListener("click", function (event) {
    const target = event.target.closest("button, a");
    if (!target) return;
    target.style.opacity = "0.6";
    setTimeout(function () {
      target.style.opacity = "";
    }, 150);
  });

  const navbar = document.querySelector("header.navbar");
  navbar.style.position = "sticky";
  navbar.style.top = "0";
  navbar.style.zIndex = "1000";
  navbar.style.transition = "transform 0.3s";

  let lastScroll = 0;
  window.addEventListener("scroll", function () {
    const goingDown = window.scrollY > lastScroll;
    navbar.style.transform =
      goingDown && window.scrollY > 80 ? "translateY(-100%)" : "";
    lastScroll = window.scrollY;
  });
});
