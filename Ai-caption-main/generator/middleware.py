import logging
import time

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse


logger = logging.getLogger(__name__)


class CorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = request.headers.get("Origin")
        if request.method == "OPTIONS" and self._is_allowed_origin(origin):
            response = HttpResponse(status=204)
        else:
            response = self.get_response(request)

        if self._is_allowed_origin(origin):
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
            response["Access-Control-Allow-Headers"] = "Authorization, Content-Type, X-Captionly-Key"
            response["Access-Control-Max-Age"] = "86400"
        return response

    def _is_allowed_origin(self, origin):
        return bool(origin and origin in getattr(settings, "CORS_ALLOWED_ORIGINS", []))


class JsonErrorMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            return self.get_response(request)
        except Exception as exc:
            logger.exception("Unhandled API error: %s", exc)
            if request.path.startswith("/api/"):
                return JsonResponse({"error": "Internal server error"}, status=500)
            raise


class SimpleRateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith("/api/"):
            return self.get_response(request)

        limit = getattr(settings, "API_RATE_LIMIT_PER_MINUTE", 90)
        window = 60
        ident = self._identity(request)
        key = f"rl:{ident}:{int(time.time() // window)}"
        current = cache.get(key, 0) + 1
        cache.set(key, current, timeout=window + 5)
        if current > limit:
            return JsonResponse({"error": "Rate limit exceeded. Please try again soon."}, status=429)
        return self.get_response(request)

    def _identity(self, request):
        auth = request.headers.get("Authorization", "")
        if auth:
            return auth[-32:]
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "anonymous")
