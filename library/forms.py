
from django import forms

from .models import Book


class BookForm(forms.ModelForm):
    """Validate the fields an administrator can add or edit."""

    class Meta:
        model = Book
        fields = ("title", "author", "category", "description")
        widgets = {
            "title": forms.TextInput(attrs={
                "minlength": "2",
                "maxlength": "100",
                "required": "required",
            }),
            "author": forms.TextInput(attrs={
                "maxlength": "100",
                "required": "required",
                # Hyphen escaped: browsers compile `pattern` with the `v` flag,
                # where an unescaped "-" in a class is a syntax error.
                "pattern": r"[A-Za-z .\-]+",
                "title": "Letters, spaces, dots and hyphens only.",
            }),
            "category": forms.Select(attrs={"required": "required"}),
            "description": forms.Textarea(attrs={
                "minlength": "20",
                "maxlength": "500",
                "required": "required",
                "rows": 6,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Force users to choose a real category.
        self.fields["category"].choices = [
            ("", "Select a category"),
            *Book.Category.choices,
        ]


class BookSearchForm(forms.Form):
    """Validate optional GET filters."""

    title = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            "placeholder": "Search by title",
        }),
    )

    author = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            "placeholder": "Search by author",
        }),
    )

    category = forms.ChoiceField(
        required=False,
        choices=[
            ("", "All categories"),
            *Book.Category.choices,
        ],
    )
