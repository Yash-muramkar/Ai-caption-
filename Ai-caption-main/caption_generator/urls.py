from django.contrib import admin
from django.http import HttpResponse, JsonResponse
from django.urls import path, include


def empty_response(_request):
    return HttpResponse(status=204)


def empty_json_response(_request):
    return JsonResponse({})

urlpatterns = [
    path("admin/", admin.site.urls),
    path("favicon.ico", empty_response),
    path(".well-known/appspecific/com.chrome.devtools.json", empty_json_response),
    path("", include("generator.urls")),
]
