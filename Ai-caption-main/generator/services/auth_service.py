import hashlib
import random
import secrets
from datetime import timedelta

import django
import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

from ..auth_utils import create_access_token
from ..models import EmailToken, RefreshToken, UserProfile, Workspace, WorkspaceMembership
from .notification_service import notify_user
from django.shortcuts import redirect

def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_otp_code(length=6):
    return "".join(str(random.randint(0, 9)) for _ in range(length))


def issue_refresh_token(user, request=None):
    token = secrets.token_urlsafe(48)
    RefreshToken.objects.create(
        user=user,
        token_hash=hash_token(token),
        expires_at=timezone.now() + timedelta(days=30),
        user_agent=(request.META.get("HTTP_USER_AGENT", "")[:255] if request else ""),
        ip_address=(request.META.get("REMOTE_ADDR") if request else None),
    )
    return token


def issue_token_pair(user, request=None):
    return {
        "access": create_access_token(user),
        "refresh": issue_refresh_token(user, request=request),
    }


def rotate_refresh_token(refresh_token, request=None):
    stored = RefreshToken.objects.select_related("user").filter(token_hash=hash_token(refresh_token)).first()
    if not stored or not stored.is_active():
        return None
    stored.revoked_at = timezone.now()
    stored.save(update_fields=["revoked_at", "updated_at"])
    return {"user": stored.user, **issue_token_pair(stored.user, request=request)}


def create_email_token(user, purpose, ttl_hours=24, token=None):
    if token is None:
        token = secrets.token_urlsafe(36)
    EmailToken.objects.create(
        user=user,
        purpose=purpose,
        token_hash=hash_token(token),
        expires_at=timezone.now() + timedelta(hours=ttl_hours),
    )
    return token


def consume_email_token(token, purpose):
    stored = EmailToken.objects.select_related("user").filter(
        token_hash=hash_token(token),
        purpose=purpose,
    ).first()
    if not stored or not stored.is_active():
        return None
    stored.used_at = timezone.now()
    stored.save(update_fields=["used_at", "updated_at"])
    return stored.user


def ensure_profile_and_workspace(user, referral_code=""):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    if referral_code and not profile.referred_by:
        referrer = UserProfile.objects.filter(referral_code=referral_code).select_related("user").first()
        if referrer and referrer.user_id != user.id:
            profile.referred_by = referrer.user
            profile.save(update_fields=["referred_by", "updated_at"])
    workspace, created = Workspace.objects.get_or_create(owner=user, defaults={"name": f"{user.username}'s Workspace"})
    if created:
        WorkspaceMembership.objects.create(workspace=workspace, user=user, role=WorkspaceMembership.ROLE_OWNER)
    return profile


def send_verification_email(user, request):
    otp = generate_otp_code(6)
    create_email_token(user, EmailToken.PURPOSE_VERIFY, ttl_hours=48, token=otp)
    frontend_url = getattr(settings, "FRONTEND_URL", "http://127.0.0.1:5173")
    verify_url = f"{frontend_url}/verify-email?email={user.email}"
    notify_user(
        user,
        "Verify your Captionly AI email",
        f"Your Captionly verification code is: {otp}\n\nEnter it on this page: {verify_url}",
    )
    return verify_url


def send_password_reset_email(user):
    token = create_email_token(user, EmailToken.PURPOSE_PASSWORD_RESET, ttl_hours=2)
    frontend_url = getattr(settings, "FRONTEND_URL", "http://127.0.0.1:5173")
    reset_url = f"{frontend_url}/reset-password?token={token}"
    notify_user(user, "Reset your Captionly AI password", f"Reset your password: {reset_url}")
    return reset_url

def login_with_google(id_token):
    response = requests.get("https://oauth2.googleapis.com/tokeninfo", params={"id_token": id_token}, timeout=15)
    if response.status_code >= 400:
        return None
    data = response.json()
    email = data.get("email")
    google_sub = data.get("sub")
    expected_audience = getattr(settings, "GOOGLE_CLIENT_ID", "")
    if expected_audience and data.get("aud") != expected_audience:
        return None
    if not email or not google_sub:
        return None
    User = get_user_model()
    user = User.objects.filter(email__iexact=email).first()
    if not user:
        base_username = email.split("@")[0][:24] or "captionly"
        username = base_username
        suffix = 1
        while User.objects.filter(username=username).exists():
            suffix += 1
            username = f"{base_username}{suffix}"
        user = User.objects.create_user(username=username, email=email, password=secrets.token_urlsafe(24))
    profile = ensure_profile_and_workspace(user)
    profile.google_sub = google_sub
    profile.email_verified = data.get("email_verified") in (True, "true", "True")
    profile.save(update_fields=["google_sub", "email_verified", "updated_at"])
    return user
