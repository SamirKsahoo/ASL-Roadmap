from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def send_email(to_email, message, subject="ASL Roadmap Notification"):

    try:

        result = send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[to_email],
            fail_silently=False
        )

        if result == 1:
            return {
                "success": True,
                "message": "Email sent successfully."
            }

        return {
            "success": False,
            "message": "Email could not be sent."
        }

    except Exception as e:

        logger.exception("Email sending failed.")

        return {
            "success": False,
            "message": str(e)
        }