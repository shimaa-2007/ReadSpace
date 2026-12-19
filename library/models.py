from django.conf import settings
from django.core.validators import MinLengthValidator, MaxLengthValidator, RegexValidator
from django.db import models


class Book(models.Model):
    class Category(models.TextChoices):
        FICTION = "Fiction", "Fiction"
        SCIENCE = "Science", "Science"
        HISTORY = "History", "History"
        TECHNOLOGY = "Technology", "Technology"
        BIOGRAPHY = "Biography", "Biography"

    class Status(models.TextChoices):
        AVAILABLE = "Available", "Available"
        BORROWED = "Borrowed", "Borrowed"

    author_validator = RegexValidator(
        regex=r"^[A-Za-z .\-]+$",
        message="Author name may contain only letters, spaces, dots, and hyphens.",
    )

    title = models.CharField(
        max_length=100,
        validators=[MinLengthValidator(2)],
    )
    author = models.CharField(
        max_length=100,
        validators=[author_validator],
    )
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
    )
    description = models.TextField(
        max_length=500,
        validators=[
            MinLengthValidator(20),
            MaxLengthValidator(500),
        ],
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    borrowed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="borrowed_books",
    )
    borrow_date = models.DateTimeField(
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.title} - {self.author}"