"""Root URL configuration for AHMS."""

from django.contrib import admin
from django.urls import path, include
from django.shortcuts import render


def landing_page_view(request):
    """Public marketing landing page."""
    return render(request, "landing.html")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    # Allauth URLs for Google OAuth (must come after accounts URLs)
    path("accounts/", include("allauth.urls")),
    path("portfolio/", include("portfolio.urls")),
    path("", landing_page_view, name="root"),
]
