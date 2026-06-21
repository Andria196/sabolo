from django.utils import timezone
from rest_framework import serializers

from .models import Author, Book, Genre, Loan, Review


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("id", "full_name", "bio", "birth_date")


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ("id", "name")


class BookSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True)
    genres = serializers.PrimaryKeyRelatedField(queryset=Genre.objects.all(), many=True, required=False)
    is_available = serializers.BooleanField(read_only=True)

    class Meta:
        model = Book
        fields = (
            "id",
            "title",
            "author",
            "author_name",
            "genres",
            "isbn",
            "published_date",
            "summary",
            "total_copies",
            "available_copies",
            "is_available",
            "created_at",
        )
        read_only_fields = ("created_at",)


class LoanSerializer(serializers.ModelSerializer):
    member_username = serializers.CharField(source="member.user.username", read_only=True)
    book_title = serializers.CharField(source="book.title", read_only=True)
    is_returned = serializers.BooleanField(read_only=True)

    class Meta:
        model = Loan
        fields = (
            "id",
            "member",
            "member_username",
            "book",
            "book_title",
            "borrowed_date",
            "due_date",
            "returned_date",
            "is_returned",
        )
        read_only_fields = ("borrowed_date", "member")

    def validate_book(self, book):
        if self.instance is None and book.available_copies < 1:
            raise serializers.ValidationError("No available copies for this book.")
        return book

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["member"] = request.user.member
        book = validated_data["book"]
        book.available_copies -= 1
        book.save(update_fields=["available_copies"])
        return super().create(validated_data)


class LoanReturnSerializer(serializers.ModelSerializer):
    """Used only for the 'return book' action - sets returned_date."""

    class Meta:
        model = Loan
        fields = ("id", "returned_date")
        read_only_fields = ("id",)

    def update(self, instance, validated_data):
        if instance.returned_date is None:
            instance.returned_date = timezone.now().date()
            instance.save(update_fields=["returned_date"])
            book = instance.book
            book.available_copies += 1
            book.save(update_fields=["available_copies"])
        return instance


class ReviewSerializer(serializers.ModelSerializer):
    member_username = serializers.CharField(source="member.user.username", read_only=True)
    book_title = serializers.CharField(source="book.title", read_only=True)

    class Meta:
        model = Review
        fields = (
            "id",
            "member",
            "member_username",
            "book",
            "book_title",
            "rating",
            "comment",
            "created_at",
        )
        read_only_fields = ("created_at", "member")

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["member"] = request.user.member
        return super().create(validated_data)
