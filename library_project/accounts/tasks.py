import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=10)
def send_registration_email(self, user_email, username):
    
    try:
        subject = "Welcome to the Library!"
        message = (
            f"Hi {username},\n\n"
            "Thank you for registering at our Library Management System. "
            "You can now browse books, borrow titles and leave reviews.\n\n"
            "Happy reading!"
        )
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user_email],
            fail_silently=False,
        )
        logger.info("Registration email sent to %s", user_email)
        return f"Email sent to {user_email}"
    except Exception as exc:
        logger.error("Failed to send registration email to %s: %s", user_email, exc)
        raise self.retry(exc=exc)
