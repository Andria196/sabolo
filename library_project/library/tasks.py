import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def check_overdue_loans():
    """
    Long-running periodic-style task: scans all active loans and emails
    members whose books are overdue. Simulates a heavier operation by
    iterating through all unreturned loans.
    """
    from library.models import Loan

    today = timezone.now().date()
    overdue_loans = Loan.objects.filter(returned_date__isnull=True, due_date__lt=today)
    notified = 0

    for loan in overdue_loans:
        send_mail(
            subject="Overdue Book Reminder",
            message=(
                f"Hi {loan.member.user.username}, the book '{loan.book.title}' "
                f"was due on {loan.due_date}. Please return it as soon as possible."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[loan.member.user.email],
            fail_silently=True,
        )
        notified += 1

    logger.info("Overdue check complete. %s members notified.", notified)
    return f"{notified} overdue notifications sent"


@shared_task
def send_review_thank_you_email(member_email, book_title):
    """Sends a short thank-you email after a member submits a book review."""
    send_mail(
        subject="Thanks for your review!",
        message=f"Thank you for reviewing '{book_title}'. We appreciate your feedback!",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[member_email],
        fail_silently=True,
    )
    return f"Thank-you email sent to {member_email}"
