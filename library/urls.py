from django.urls import path

from . import admin_views, views

app_name = "library"

urlpatterns = [
    path("", views.home, name="home"),
    path("books/", views.book_list, name="book_list"),
    path("books/<int:pk>/", views.book_detail, name="book_detail"),
    path("books/<int:pk>/borrow/", views.borrow_book, name="borrow_book"),
    path("books/<int:pk>/return/", views.return_book, name="return_book"),
    path("my-books/", views.my_books, name="my_books"),
    path("manage/books/", admin_views.admin_book_list, name="admin_book_list"),
    path("manage/books/new/", admin_views.book_create, name="book_create"),
    path("manage/books/<int:pk>/edit/", admin_views.book_edit, name="book_edit"),
    path("manage/books/<int:pk>/delete/", admin_views.book_delete, name="book_delete"),
]