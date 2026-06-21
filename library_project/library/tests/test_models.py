import datetime

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from accounts.models import Member
from library.models import Author, Book, Genre, Loan, Review


class ModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="reader", password="pass1234", email="reader@example.com")
        self.member = Member.objects.create(user=self.user)
        self.author = Author.objects.create(full_name="George Orwell")
        self.genre = Genre.objects.create(name="Dystopian")
        self.book = Book.objects.create(
            title="1984",
            author=self.author,
            isbn="9780451524935",
            total_copies=3,
            available_copies=3,
        )
        self.book.genres.add(self.genre)

    def test_member_one_to_one_with_user(self):
        self.assertEqual(self.member.user, self.user)
        self.assertEqual(self.user.member, self.member)

    def test_book_foreign_key_to_author(self):
        self.assertEqual(self.book.author, self.author)
        self.assertIn(self.book, self.author.books.all())

    def test_book_many_to_many_genres(self):
        self.assertIn(self.genre, self.book.genres.all())
        self.assertIn(self.book, self.genre.books.all())

    def test_book_is_available_property(self):
        self.assertTrue(self.book.is_available)
        self.book.available_copies = 0
        self.book.save()
        self.assertFalse(self.book.is_available)

    def test_loan_creation_and_str(self):
        due = timezone.now().date() + datetime.timedelta(days=14)
        loan = Loan.objects.create(member=self.member, book=self.book, due_date=due)
        self.assertFalse(loan.is_returned)
        self.assertEqual(str(loan), f"{self.user.username} -> {self.book.title}")

    def test_loan_marked_returned(self):
        due = timezone.now().date() + datetime.timedelta(days=14)
        loan = Loan.objects.create(member=self.member, book=self.book, due_date=due)
        loan.returned_date = timezone.now().date()
        loan.save()
        self.assertTrue(loan.is_returned)

    def test_review_rating_and_unique_constraint(self):
        Review.objects.create(member=self.member, book=self.book, rating=5, comment="Great book!")
        with self.assertRaises(Exception):
            Review.objects.create(member=self.member, book=self.book, rating=4)
