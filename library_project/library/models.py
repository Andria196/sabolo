from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from accounts.models import Member


class Author(models.Model):
    full_name = models.CharField(max_length=150)
    bio = models.TextField(blank=True)
    birth_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name


class Genre(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Book(models.Model):
    """
    Central model of the system.
    ForeignKey -> Author (one author can have many books)
    ManyToManyField -> Genre (a book can belong to multiple genres)
    """

    title = models.CharField(max_length=200)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="books")
    genres = models.ManyToManyField(Genre, related_name="books", blank=True)
    isbn = models.CharField(max_length=13, unique=True)
    published_date = models.DateField(null=True, blank=True)
    summary = models.TextField(blank=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def is_available(self):
        return self.available_copies > 0


class Loan(models.Model):
    """
    Represents a member borrowing a book.
    ForeignKey -> Member, ForeignKey -> Book
    """

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="loans")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="loans")
    borrowed_date = models.DateField(auto_now_add=True)
    due_date = models.DateField()
    returned_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-borrowed_date"]

    def __str__(self):
        return f"{self.member.user.username} -> {self.book.title}"

    @property
    def is_returned(self):
        return self.returned_date is not None


class Review(models.Model):
    """
    Member's review/rating of a book.
    ForeignKey -> Member, ForeignKey -> Book
    """

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="reviews")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("member", "book")

    def __str__(self):
        return f"{self.book.title} - {self.rating}/5 by {self.member.user.username}"
