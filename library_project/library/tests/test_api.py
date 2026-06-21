import datetime

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import Member
from library.models import Author, Book, Genre, Loan


class BaseAPITestCase(APITestCase):
    def setUp(self):
        self.staff_user = User.objects.create_user(
            username="admin_staff", password="pass1234", email="staff@example.com", is_staff=True
        )
        Member.objects.create(user=self.staff_user)

        self.regular_user = User.objects.create_user(
            username="regular_member", password="pass1234", email="member@example.com"
        )
        self.member = Member.objects.create(user=self.regular_user)

        self.author = Author.objects.create(full_name="J.K. Rowling")
        self.genre = Genre.objects.create(name="Fantasy")
        self.book = Book.objects.create(
            title="Harry Potter and the Philosopher's Stone",
            author=self.author,
            isbn="9780747532699",
            total_copies=5,
            available_copies=5,
        )
        self.book.genres.add(self.genre)

    def authenticate(self, user):
        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")


class BookAPITests(BaseAPITestCase):
    def test_list_books_requires_authentication(self):
        url = reverse("book-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_can_list_books(self):
        self.authenticate(self.regular_user)
        url = reverse("book-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_regular_user_cannot_create_book(self):
        self.authenticate(self.regular_user)
        url = reverse("book-list")
        payload = {"title": "New Book", "author": self.author.id, "isbn": "1112223334445"}
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_user_can_create_book(self):
        self.authenticate(self.staff_user)
        url = reverse("book-list")
        payload = {
            "title": "New Book",
            "author": self.author.id,
            "isbn": "1112223334445",
            "total_copies": 2,
            "available_copies": 2,
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Book.objects.count(), 2)

    def test_staff_user_can_update_book(self):
        self.authenticate(self.staff_user)
        url = reverse("book-detail", args=[self.book.id])
        response = self.client.patch(url, {"title": "Updated Title"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.book.refresh_from_db()
        self.assertEqual(self.book.title, "Updated Title")

    def test_staff_user_can_delete_book(self):
        self.authenticate(self.staff_user)
        url = reverse("book-detail", args=[self.book.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Book.objects.count(), 0)


class LoanAPITests(BaseAPITestCase):
    def test_member_can_borrow_book(self):
        self.authenticate(self.regular_user)
        url = reverse("loan-list")
        due = (timezone.now().date() + datetime.timedelta(days=14)).isoformat()
        response = self.client.post(url, {"book": self.book.id, "due_date": due}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 4)

    def test_member_only_sees_own_loans(self):
        due = timezone.now().date() + datetime.timedelta(days=14)
        Loan.objects.create(member=self.member, book=self.book, due_date=due)

        other_user = User.objects.create_user(username="other", password="pass1234")
        other_member = Member.objects.create(user=other_user)
        Loan.objects.create(member=other_member, book=self.book, due_date=due)

        self.authenticate(self.regular_user)
        url = reverse("loan-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_return_book_action_restocks_copy(self):
        due = timezone.now().date() + datetime.timedelta(days=14)
        loan = Loan.objects.create(member=self.member, book=self.book, due_date=due)
        self.book.available_copies -= 1
        self.book.save()

        self.authenticate(self.regular_user)
        url = reverse("loan-return-book", args=[loan.id])
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        loan.refresh_from_db()
        self.book.refresh_from_db()
        self.assertIsNotNone(loan.returned_date)
        self.assertEqual(self.book.available_copies, 5)


class ReviewAPITests(BaseAPITestCase):
    def test_member_can_create_review(self):
        self.authenticate(self.regular_user)
        url = reverse("review-list")
        response = self.client.post(
            url, {"book": self.book.id, "rating": 5, "comment": "Amazing!"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_member_cannot_edit_others_review(self):
        other_user = User.objects.create_user(username="otherreviewer", password="pass1234")
        other_member = Member.objects.create(user=other_user)
        from library.models import Review

        review = Review.objects.create(member=other_member, book=self.book, rating=3, comment="OK")

        self.authenticate(self.regular_user)
        url = reverse("review-detail", args=[review.id])
        response = self.client.patch(url, {"rating": 1}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
