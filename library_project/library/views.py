from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .models import Author, Book, Genre, Loan, Review
from .permissions import IsOwnerOrReadOnly, IsStaffOrReadOnly
from .serializers import (
    AuthorSerializer,
    BookSerializer,
    GenreSerializer,
    LoanReturnSerializer,
    LoanSerializer,
    ReviewSerializer,
)
from .tasks import send_review_thank_you_email

CACHE_TTL = 60 * 5  # 5 minutes


@extend_schema_view(
    list=extend_schema(tags=["Authors"]),
    retrieve=extend_schema(tags=["Authors"]),
    create=extend_schema(tags=["Authors"]),
    update=extend_schema(tags=["Authors"]),
    partial_update=extend_schema(tags=["Authors"]),
    destroy=extend_schema(tags=["Authors"]),
)
class AuthorViewSet(viewsets.ModelViewSet):
    """Full CRUD for Authors. Read = any authenticated user, Write = staff only."""

    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = (IsStaffOrReadOnly,)


@extend_schema_view(
    list=extend_schema(tags=["Genres"]),
    retrieve=extend_schema(tags=["Genres"]),
    create=extend_schema(tags=["Genres"]),
    update=extend_schema(tags=["Genres"]),
    partial_update=extend_schema(tags=["Genres"]),
    destroy=extend_schema(tags=["Genres"]),
)
class GenreViewSet(viewsets.ModelViewSet):
    """Full CRUD for Genres. Read = any authenticated user, Write = staff only."""

    queryset = Genre.objects.all()
    serializer_class = GenreSerializer
    permission_classes = (IsStaffOrReadOnly,)


@extend_schema_view(
    list=extend_schema(tags=["Books"], description="List all books. Cached for 5 minutes for speed."),
    retrieve=extend_schema(tags=["Books"]),
    create=extend_schema(tags=["Books"]),
    update=extend_schema(tags=["Books"]),
    partial_update=extend_schema(tags=["Books"]),
    destroy=extend_schema(tags=["Books"]),
)
class BookViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for Books.
    The `list` endpoint is cached (unique key per query string, 5 min timeout)
    to demonstrate the required caching mechanism.
    """

    queryset = Book.objects.select_related("author").prefetch_related("genres").all()
    serializer_class = BookSerializer
    permission_classes = (IsStaffOrReadOnly,)

    @method_decorator(cache_page(CACHE_TTL, key_prefix="book_list"))
    @method_decorator(vary_on_headers("Authorization"))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


@extend_schema_view(
    list=extend_schema(tags=["Loans"]),
    retrieve=extend_schema(tags=["Loans"]),
    create=extend_schema(tags=["Loans"]),
    update=extend_schema(tags=["Loans"]),
    partial_update=extend_schema(tags=["Loans"]),
    destroy=extend_schema(tags=["Loans"]),
)
class LoanViewSet(viewsets.ModelViewSet):
    """
    CRUD for Loans (borrowing a book). Members only see/manage their own
    loans unless they are staff.
    """

    serializer_class = LoanSerializer
    permission_classes = (permissions.IsAuthenticated, IsOwnerOrReadOnly)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "user"

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Loan.objects.select_related("member__user", "book").all()
        return Loan.objects.select_related("member__user", "book").filter(member__user=user)

    def get_serializer_context(self):
        return {"request": self.request}

    @extend_schema(tags=["Loans"], description="Mark a loan as returned and restock the book copy.")
    @action(detail=True, methods=["post"])
    def return_book(self, request, pk=None):
        loan = self.get_object()
        serializer = LoanReturnSerializer(loan, data={}, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(LoanSerializer(loan).data, status=status.HTTP_200_OK)


@extend_schema_view(
    list=extend_schema(tags=["Reviews"]),
    retrieve=extend_schema(tags=["Reviews"]),
    create=extend_schema(tags=["Reviews"]),
    update=extend_schema(tags=["Reviews"]),
    partial_update=extend_schema(tags=["Reviews"]),
    destroy=extend_schema(tags=["Reviews"]),
)
class ReviewViewSet(viewsets.ModelViewSet):
    """CRUD for book Reviews. Anyone authenticated can read; only the
    author of a review can edit/delete it."""

    queryset = Review.objects.select_related("member__user", "book").all()
    serializer_class = ReviewSerializer
    permission_classes = (permissions.IsAuthenticated, IsOwnerOrReadOnly)

    def get_serializer_context(self):
        return {"request": self.request}

    def perform_create(self, serializer):
        review = serializer.save()
        send_review_thank_you_email.delay(review.member.user.email, review.book.title)
