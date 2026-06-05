import hashlib
import hmac
import json
import random
import re
import secrets
from datetime import timedelta

import cv2
import requests
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .auth_utils import create_access_token, get_bearer_user, jwt_required
from .blip_model import generate_blip_captions
from .models import (
    ApiKey,
    EmailToken,
    GeneratedCaption,
    Payment,
    PublicApiUsage,
    RefreshToken,
    UserProfile,
    Workspace,
    WorkspaceMembership,
)
from .ocr_utils import extract_text
from .services.ai_tools import build_caption_prompt, generate_ai_tool
from .services.audit_service import log_activity
from .services.auth_service import (
    consume_email_token,
    ensure_profile_and_workspace,
    hash_token,
    issue_token_pair,
    login_with_google,
    rotate_refresh_token,
    send_password_reset_email,
    send_verification_email,
)
from .services.groq_service import generate_instagram_caption
from .validators import clean_text, validate_upload


PLAN_DETAILS = {
    "free": {"name": "Free", "amount": 0, "duration_days": 0, "limit": 5},
    "weekly": {"name": "Weekly Unlimited", "amount": 99, "duration_days": 7, "limit": None},
    "monthly": {"name": "Monthly Unlimited", "amount": 299, "duration_days": 30, "limit": None},
}

CAPTION_OPTIONS = {
    "tones": [choice[0] for choice in GeneratedCaption.TONE_CHOICES],
    "lengths": [choice[0] for choice in GeneratedCaption.LENGTH_CHOICES],
    "platforms": [choice[0] for choice in GeneratedCaption.PLATFORM_CHOICES],
    "languages": ["English", "Hindi", "Spanish", "French", "German", "Arabic", "Portuguese", "Japanese"],
    "emoji_levels": [0, 1, 2, 3, 4, 5],
}


def _json_body(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        raise ValidationError("Invalid JSON.")


def _error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def _extract_phone_numbers(ocr_text):
    phone_pattern = r"(\+91[\s-]?[6-9]\d{9}|91[\s-]?[6-9]\d{9}|[6-9]\d{9})"
    raw_numbers = re.findall(phone_pattern, ocr_text or "")
    clean_numbers = []
    for num in raw_numbers:
        cleaned = re.sub(r"[\s-]", "", num)
        if cleaned.startswith("91") and len(cleaned) == 12:
            cleaned = "+" + cleaned
        if len(cleaned) == 10:
            cleaned = "+91" + cleaned
        clean_numbers.append(cleaned)
    return sorted(set(clean_numbers))


def _extract_websites(ocr_text):
    website_pattern = r"((?:https?://)?(?:www\.)?[a-zA-Z0-9-]+\.[a-zA-Z]{2,})"
    return sorted({site.strip().replace(" ", "").replace(",", ".") for site in re.findall(website_pattern, ocr_text or "")})


def _get_profile(user):
    profile, _created = UserProfile.objects.get_or_create(user=user)
    if profile.plan != UserProfile.PLAN_FREE and not profile.is_premium_active():
        profile.plan = UserProfile.PLAN_FREE
        profile.save(update_fields=["plan", "updated_at"])
    return profile


def _profile_payload(user):
    profile = _get_profile(user)
    return {
        "plan": profile.plan,
        "is_premium": profile.is_premium_active(),
        "premium_until": profile.premium_until.isoformat() if profile.premium_until else None,
        "free_used": profile.free_generations_used,
        "free_limit": 5,
        "free_remaining": profile.remaining_free_generations(),
        "email_verified": profile.email_verified,
        "referral_code": profile.referral_code,
    }


def _workspace_payload(user):
    memberships = WorkspaceMembership.objects.select_related("workspace").filter(user=user)
    return [{"id": m.workspace_id, "name": m.workspace.name, "role": m.role} for m in memberships]


def _user_payload(user):
    return {
        "id": user.pk,
        "username": user.get_username(),
        "email": user.email,
        "is_staff": user.is_staff,
        "usage": _profile_payload(user),
        "workspaces": _workspace_payload(user),
    }


def _auth_payload(user, request):
    tokens = issue_token_pair(user, request=request)
    return {"access": tokens["access"], "refresh": tokens["refresh"], "user": _user_payload(user)}


def _caption_payload(item):
    return {
        "id": item.pk,
        "caption": item.final_caption,
        "hashtags": item.hashtags,
        "tone": item.tone,
        "length": item.length,
        "platform": item.platform,
        "language": item.language,
        "emoji_level": item.emoji_level,
        "ai_model": item.ai_model,
        "created_at": item.created_at.isoformat(),
    }


def _caption_options_from_request(request):
    data = request.POST
    tone = clean_text(data.get("tone"), 30, "friendly")
    length = clean_text(data.get("length"), 20, "medium")
    platform = clean_text(data.get("platform"), 30, "instagram")
    language = clean_text(data.get("language"), 40, "English")
    emoji_level = int(data.get("emoji_level") or 2)
    if tone not in CAPTION_OPTIONS["tones"]:
        raise ValidationError("Unsupported tone.")
    if length not in CAPTION_OPTIONS["lengths"]:
        raise ValidationError("Unsupported caption length.")
    if platform not in CAPTION_OPTIONS["platforms"]:
        raise ValidationError("Unsupported platform.")
    if emoji_level not in CAPTION_OPTIONS["emoji_levels"]:
        raise ValidationError("Emoji level must be between 0 and 5.")
    return {"tone": tone, "length": length, "platform": platform, "language": language, "emoji_level": emoji_level}


def health_api(_request):
    return JsonResponse({"status": "ok", "service": "captionly-backend", "frontend": settings.FRONTEND_URL})


@csrf_exempt
def signup_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    try:
        payload = _json_body(request)
        username = clean_text(payload.get("username"), 80)
        email = clean_text(payload.get("email"), 254)
        password = payload.get("password", "")
    except ValidationError as exc:
        return _error(str(exc))
    if len(username) < 3:
        return _error("Username must be at least 3 characters")
    if len(password) < 8:
        return _error("Password must be at least 8 characters")
    if User.objects.filter(Q(username__iexact=username) | Q(email__iexact=email)).exists():
        return _error("A user with this username or email already exists")
    user = User.objects.create_user(username=username, email=email, password=password)
    ensure_profile_and_workspace(user, payload.get("referral_code", ""))
    verify_url = send_verification_email(user, request)
    log_activity(user, "auth.signup", request=request)
    response_data = {"success": True, "email": email, "message": "Verification code sent to your email. Please verify before logging in."}
    if settings.DEBUG or "console" in getattr(settings, "EMAIL_BACKEND", ""):
        response_data["verify_url"] = verify_url
    return JsonResponse(response_data, status=201)


@csrf_exempt
def resend_verification_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    payload = _json_body(request)
    email = clean_text(payload.get("email"), 254)
    user = User.objects.filter(email__iexact=email).first()
    if not user:
        return _error("No account found with that email", 404)
    profile = _get_profile(user)
    if profile.email_verified:
        return JsonResponse({"success": True, "message": "Email already verified."})
    verify_url = send_verification_email(user, request)
    log_activity(user, "auth.resend_verification", request=request)
    response_data = {"success": True, "message": "Verification code resent to your email."}
    if settings.DEBUG or "console" in getattr(settings, "EMAIL_BACKEND", ""):
        response_data["verify_url"] = verify_url
    return JsonResponse(response_data)


@csrf_exempt
def login_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    payload = _json_body(request)
    username = clean_text(payload.get("username"), 254)
    password = payload.get("password", "")
    user = authenticate(request, username=username, password=password)
    if not user:
        match = User.objects.filter(email__iexact=username).first()
        user = authenticate(request, username=match.username, password=password) if match else None
    if not user:
        return _error("Invalid username/email or password", 401)
    profile = _get_profile(user)
    if not profile.email_verified:
        verify_url = send_verification_email(user, request)
        log_activity(user, "auth.login_blocked_unverified", request=request)
        response_data = {"success": False, "message": "Email not verified. A verification code has been sent to your email."}
        if settings.DEBUG or "console" in getattr(settings, "EMAIL_BACKEND", ""):
            response_data["verify_url"] = verify_url
        return JsonResponse(response_data, status=403)

    ensure_profile_and_workspace(user)
    log_activity(user, "auth.login", request=request)
    return JsonResponse(_auth_payload(user, request))


@csrf_exempt
def google_oauth_api(request):
    if request.method != "POST":
        return _error("Google login expects a POST request with an id_token.", 405)
    payload = _json_body(request)
    user = login_with_google(payload.get("id_token", ""))
    if not user:
        return _error("Google login failed", 401)
    log_activity(user, "auth.google_login", request=request)
    return JsonResponse(_auth_payload(user, request))


@csrf_exempt
def refresh_token_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    result = rotate_refresh_token(_json_body(request).get("refresh", ""), request=request)
    if not result:
        return _error("Invalid refresh token", 401)
    return JsonResponse({"access": result["access"], "refresh": result["refresh"], "user": _user_payload(result["user"])})


@csrf_exempt
def forgot_password_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    identifier = clean_text(_json_body(request).get("email"), 254)
    user = User.objects.filter(Q(email__iexact=identifier) | Q(username__iexact=identifier)).first()
    response_data = {"success": True}
    if user:
        reset_url = send_password_reset_email(user)
        log_activity(user, "auth.password_reset_requested", request=request)
        if settings.DEBUG or "console" in getattr(settings, "EMAIL_BACKEND", ""):
            response_data["reset_url"] = reset_url
    return JsonResponse(response_data)


@csrf_exempt
def reset_password_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    payload = _json_body(request)
    password = payload.get("password", "")
    if len(password) < 8:
        return _error("Password must be at least 8 characters")
    user = consume_email_token(payload.get("token", ""), EmailToken.PURPOSE_PASSWORD_RESET)
    if not user:
        return _error("Invalid or expired reset link", 400)
    user.set_password(password)
    user.save(update_fields=["password"])
    RefreshToken.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=timezone.now())
    log_activity(user, "auth.password_reset_completed", request=request)
    return JsonResponse({"success": True})


@csrf_exempt
def verify_email_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    user = consume_email_token(_json_body(request).get("token", ""), EmailToken.PURPOSE_VERIFY)
    if not user:
        return _error("Invalid or expired verification code", 400)
    profile = _get_profile(user)
    profile.email_verified = True
    profile.save(update_fields=["email_verified", "updated_at"])
    log_activity(user, "auth.email_verified", request=request)
    return JsonResponse({"success": True, "user": _user_payload(user)})


def current_user_api(request):
    user = get_bearer_user(request)
    if not user:
        return JsonResponse({"user": None}, status=401)
    ensure_profile_and_workspace(user)
    return JsonResponse({"user": _user_payload(user)})


def plans_api(_request):
    return JsonResponse({
        "plans": [
            {"id": "free", "name": "Free", "price": 0, "duration": "Lifetime", "caption_limit": 5},
            {"id": "weekly", "name": "Weekly Unlimited", "price": 99, "duration": "7 days", "caption_limit": None},
            {"id": "monthly", "name": "Monthly Unlimited", "price": 299, "duration": "30 days", "caption_limit": None},
        ],
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
    })


@csrf_exempt
@jwt_required
def create_razorpay_order_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        return _error("Razorpay keys are not configured", 500)
    plan = _json_body(request).get("plan")
    details = PLAN_DETAILS.get(plan)
    if not details or plan == "free":
        return _error("Invalid paid plan")
    amount_paise = details["amount"] * 100
    receipt = f"captionly_{request.jwt_user.pk}_{plan}_{int(timezone.now().timestamp())}"
    response = requests.post(
        "https://api.razorpay.com/v1/orders",
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
        json={"amount": amount_paise, "currency": "INR", "receipt": receipt, "notes": {"user_id": str(request.jwt_user.pk), "plan": plan}},
        timeout=20,
    )
    if response.status_code >= 400:
        return _error("Could not create Razorpay order", 502)
    order = response.json()
    Payment.objects.create(user=request.jwt_user, plan=plan, amount=details["amount"], currency="INR", razorpay_order_id=order["id"])
    log_activity(request.jwt_user, "billing.order_created", {"plan": plan}, request)
    return JsonResponse({"key": settings.RAZORPAY_KEY_ID, "order_id": order["id"], "amount": amount_paise, "currency": "INR", "plan": plan, "name": details["name"]})


@csrf_exempt
@jwt_required
def verify_razorpay_payment_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    payload = _json_body(request)
    order_id = payload.get("razorpay_order_id", "")
    payment_id = payload.get("razorpay_payment_id", "")
    signature = payload.get("razorpay_signature", "")
    expected = hmac.new(settings.RAZORPAY_KEY_SECRET.encode("utf-8"), f"{order_id}|{payment_id}".encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return _error("Invalid payment signature")
    payment = Payment.objects.filter(user=request.jwt_user, razorpay_order_id=order_id, status=Payment.STATUS_CREATED).first()
    if not payment:
        return _error("Payment order not found", 404)
    details = PLAN_DETAILS[payment.plan]
    profile = _get_profile(request.jwt_user)
    start_at = profile.premium_until if profile.is_premium_active() else timezone.now()
    profile.plan = payment.plan
    profile.premium_until = start_at + timedelta(days=details["duration_days"])
    profile.save(update_fields=["plan", "premium_until", "updated_at"])
    payment.razorpay_payment_id = payment_id
    payment.status = Payment.STATUS_PAID
    payment.save(update_fields=["razorpay_payment_id", "status", "updated_at"])
    log_activity(request.jwt_user, "billing.payment_verified", {"plan": payment.plan}, request)
    return JsonResponse({"success": True, "user": _user_payload(request.jwt_user)})


@jwt_required
def payment_history_api(request):
    payments = Payment.objects.filter(user=request.jwt_user).order_by("-created_at")[:50]
    return JsonResponse({"payments": [{
        "id": p.id, "plan": p.plan, "amount": p.amount, "currency": p.currency,
        "status": p.status, "razorpay_order_id": p.razorpay_order_id, "created_at": p.created_at.isoformat(),
    } for p in payments]})


@csrf_exempt
@jwt_required
def subscription_api(request):
    profile = _get_profile(request.jwt_user)
    if request.method == "DELETE":
        profile.plan = UserProfile.PLAN_FREE
        profile.premium_until = None
        profile.save(update_fields=["plan", "premium_until", "updated_at"])
        log_activity(request.jwt_user, "billing.subscription_cancelled", request=request)
    return JsonResponse({"subscription": _profile_payload(request.jwt_user)})


@jwt_required
def caption_options_api(_request):
    return JsonResponse(CAPTION_OPTIONS)


def _generate_caption_for_user(request, user):
    profile = _get_profile(user)
    if not profile.can_generate():
        return _error("Free limit finished. Upgrade to continue generating captions.", 402)
    file = validate_upload(request.FILES.get("media"))
    options = _caption_options_from_request(request)
    fs = FileSystemStorage()
    filename = fs.save(file.name, file)
    path = fs.path(filename)
    if file.content_type.startswith("video"):
        video = cv2.VideoCapture(path)
        success, image = video.read()
        if not success:
            video.release()
            return _error("Could not process video.")
        frame_path = path + "_frame.jpg"
        cv2.imwrite(frame_path, image)
        video.release()
        path = frame_path
    blip_captions = generate_blip_captions(path)
    raw_caption = "\n".join(blip_captions)
    ocr_text = extract_text(path)
    prompt = build_caption_prompt(raw_caption, ocr_text, options)
    caption = generate_instagram_caption(prompt)
    cta_parts = []
    if phones := _extract_phone_numbers(ocr_text):
        cta_parts.append("Contact: " + ", ".join(phones))
    if websites := _extract_websites(ocr_text):
        cta_parts.append("Visit: " + ", ".join(websites))
    if cta_parts:
        caption = f"{caption}\n\n{' | '.join(cta_parts)}"
    hashtags = generate_ai_tool("hashtags", prompt, options)
    final_caption = f"{caption}\n\n{hashtags}"
    workspace = Workspace.objects.filter(memberships__user=user).first()
    item = GeneratedCaption.objects.create(
        user=user, workspace=workspace, media=filename, raw_caption=raw_caption, final_caption=final_caption,
        hashtags=hashtags, ai_model="blip-groq", prompt=prompt, **options,
    )
    if not profile.is_premium_active():
        profile.free_generations_used += 1
        profile.save(update_fields=["free_generations_used", "updated_at"])
    log_activity(user, "caption.generated", {"caption_id": item.id, **options}, request)
    return JsonResponse({"caption": final_caption, "item": _caption_payload(item), "usage": _profile_payload(user)})


@csrf_exempt
@jwt_required
def generate_caption(request):
    if request.method != "POST":
        return _error("Invalid request")
    try:
        return _generate_caption_for_user(request, request.jwt_user)
    except ValidationError as exc:
        return _error(str(exc))


@jwt_required
def caption_history_api(request):
    query = request.GET.get("q", "").strip()
    tone = request.GET.get("tone", "").strip()
    platform = request.GET.get("platform", "").strip()
    language = request.GET.get("language", "").strip()
    captions = GeneratedCaption.objects.filter(user=request.jwt_user).order_by("-created_at")
    if query:
        captions = captions.filter(Q(final_caption__icontains=query) | Q(hashtags__icontains=query))
    if tone:
        captions = captions.filter(tone=tone)
    if platform:
        captions = captions.filter(platform=platform)
    if language:
        captions = captions.filter(language__iexact=language)
    return JsonResponse({"captions": [_caption_payload(item) for item in captions[:100]]})


@csrf_exempt
@jwt_required
def caption_detail_api(request, caption_id):
    item = GeneratedCaption.objects.filter(pk=caption_id, user=request.jwt_user).first()
    if not item:
        return _error("Caption not found", 404)
    if request.method == "DELETE":
        item.delete()
        log_activity(request.jwt_user, "caption.deleted", {"caption_id": caption_id}, request)
        return JsonResponse({"success": True})
    if request.method == "PATCH":
        caption = clean_text(_json_body(request).get("caption"), 5000)
        item.final_caption = caption
        item.save(update_fields=["final_caption", "updated_at"])
    return JsonResponse({"caption": _caption_payload(item)})


@csrf_exempt
@jwt_required
def ai_tool_api(request, tool):
    if request.method != "POST":
        return _error("Invalid request")
    payload = _json_body(request)
    try:
        result = generate_ai_tool(tool, clean_text(payload.get("topic"), 1000), payload)
    except (ValidationError, ValueError) as exc:
        return _error(str(exc))
    log_activity(request.jwt_user, f"ai_tool.{tool}", request=request)
    return JsonResponse({"result": result})


@jwt_required
def analytics_api(request):
    if not request.jwt_user.is_staff:
        return _error("Admin access required", 403)
    paid = Payment.objects.filter(status=Payment.STATUS_PAID)
    return JsonResponse({
        "revenue": {"total": paid.aggregate(total=Sum("amount"))["total"] or 0, "payments": paid.count()},
        "users": {"total": User.objects.count(), "verified": UserProfile.objects.filter(email_verified=True).count()},
        "captions": {"total": GeneratedCaption.objects.count(), "by_platform": list(GeneratedCaption.objects.values("platform").annotate(total=Count("id")).order_by("-total"))},
        "subscriptions": list(UserProfile.objects.values("plan").annotate(total=Count("id")).order_by("plan")),
    })


@csrf_exempt
@jwt_required
def workspaces_api(request):
    if request.method == "POST":
        name = clean_text(_json_body(request).get("name"), 120, "Workspace")
        workspace = Workspace.objects.create(name=name, owner=request.jwt_user)
        WorkspaceMembership.objects.create(workspace=workspace, user=request.jwt_user, role=WorkspaceMembership.ROLE_OWNER)
        return JsonResponse({"workspace": {"id": workspace.id, "name": workspace.name, "role": "owner"}}, status=201)
    return JsonResponse({"workspaces": _workspace_payload(request.jwt_user)})


@jwt_required
def referrals_api(request):
    profile = _get_profile(request.jwt_user)
    referrals = UserProfile.objects.filter(referred_by=request.jwt_user).select_related("user").order_by("-created_at")
    return JsonResponse({"code": profile.referral_code, "referrals": [{"email": r.user.email, "joined_at": r.created_at.isoformat()} for r in referrals]})


@csrf_exempt
@jwt_required
def api_keys_api(request):
    if request.method == "POST":
        raw_key = f"cap_{secrets.token_urlsafe(32)}"
        key = ApiKey.objects.create(user=request.jwt_user, name=clean_text(_json_body(request).get("name"), 80, "Default"), key_prefix=raw_key[:12], key_hash=hash_token(raw_key))
        return JsonResponse({"api_key": raw_key, "key": {"id": key.id, "name": key.name, "prefix": key.key_prefix}}, status=201)
    keys = ApiKey.objects.filter(user=request.jwt_user, revoked_at__isnull=True).order_by("-created_at")
    return JsonResponse({"keys": [{"id": k.id, "name": k.name, "prefix": k.key_prefix, "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None} for k in keys]})


@csrf_exempt
def public_generate_api(request):
    if request.method != "POST":
        return _error("Invalid request")
    raw_key = request.headers.get("X-Captionly-Key", "")
    key = ApiKey.objects.select_related("user").filter(key_hash=hash_token(raw_key), revoked_at__isnull=True).first()
    if not key:
        return _error("Invalid API key", 401)
    key.last_used_at = timezone.now()
    key.save(update_fields=["last_used_at", "updated_at"])
    response = _generate_caption_for_user(request, key.user)
    PublicApiUsage.objects.create(user=key.user, endpoint="/api/public/generate-caption/", status_code=response.status_code)
    return response
