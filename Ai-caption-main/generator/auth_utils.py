import base64
import hashlib
import hmac
import json
import time

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import JsonResponse


JWT_TTL_SECONDS = 60 * 60 * 24


def _b64_encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64_decode(value):
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def _sign(message):
    secret = settings.SECRET_KEY.encode("utf-8")
    return _b64_encode(hmac.new(secret, message.encode("ascii"), hashlib.sha256).digest())


def create_access_token(user):
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user.pk),
        "username": user.get_username(),
        "iat": now,
        "exp": now + JWT_TTL_SECONDS,
    }

    encoded_header = _b64_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    encoded_payload = _b64_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    message = f"{encoded_header}.{encoded_payload}"
    return f"{message}.{_sign(message)}"


def get_user_from_token(token):
    try:
        encoded_header, encoded_payload, signature = token.split(".")
        message = f"{encoded_header}.{encoded_payload}"
        if not hmac.compare_digest(signature, _sign(message)):
            return None

        payload = json.loads(_b64_decode(encoded_payload))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None

        User = get_user_model()
        return User.objects.filter(pk=payload.get("sub"), is_active=True).first()
    except Exception:
        return None


def get_bearer_user(request):
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header.removeprefix("Bearer ").strip()
    return get_user_from_token(token)


def jwt_required(view_func):
    def wrapped(request, *args, **kwargs):
        user = get_bearer_user(request)
        if not user:
            return JsonResponse({"error": "Authentication required"}, status=401)

        request.jwt_user = user
        return view_func(request, *args, **kwargs)

    return wrapped
