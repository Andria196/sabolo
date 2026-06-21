from django.contrib import admin

from .models import Author, Book, Genre, Loan, Review


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("full_name", "birth_date")
    search_fields = ("full_name",)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "isbn", "available_copies", "total_copies")
    search_fields = ("title", "isbn")
    list_filter = ("genres",)
    autocomplete_fields = ("author", "genres")


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("member", "book", "borrowed_date", "due_date", "returned_date")
    list_filter = ("returned_date",)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("book", "member", "rating", "created_at")
    list_filter = ("rating",)
