from .notification_service import notify_user
from ..models import ActivityLog


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_activity(user, action, metadata=None, request=None):
    return ActivityLog.objects.create(
        user=user if getattr(user, "is_authenticated", False) else None,
        action=action,
        metadata=metadata or {},
        ip_address=client_ip(request) if request else None,
    )


def log_and_notify(user, action, subject, body, metadata=None, request=None):
    log_activity(user, action, metadata=metadata, request=request)
    notify_user(user, subject, body)
