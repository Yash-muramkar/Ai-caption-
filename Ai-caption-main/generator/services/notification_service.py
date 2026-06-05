import logging

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from ..models import Notification

logger = logging.getLogger(__name__)


def notify_user(user, subject, body):
    notification = Notification.objects.create(user=user, subject=subject, body=body)
    if user.email:
        try:
            send_mail(
                subject,
                body,
                getattr(settings, "DEFAULT_FROM_EMAIL", "Captionly AI <no-reply@captionly.local>"),
                [user.email],
                fail_silently=getattr(settings, "EMAIL_FAIL_SILENTLY", False),
            )
            notification.sent_at = timezone.now()
        except Exception as exc:
            logger.exception("Failed to send email to %s: %s", user.email, exc)
    else:
        logger.warning("Skipping email notification because user %s has no email set.", getattr(user, 'username', 'unknown'))
    notification.save(update_fields=["sent_at", "updated_at"])
    return notification
