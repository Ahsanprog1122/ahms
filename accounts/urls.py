"""accounts URL configuration."""

from django.urls import path, include
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Unified Auth & Dashboard
    path("signup/", views.auth_view, name="signup"),
    path("login/", views.auth_view, name="login"),
    path("dashboard/", views.dashboard_view, name="dashboard"),

    # Logout
    path("logout/", auth_views.LogoutView.as_view(next_page="root"), name="logout"),

    # Password Reset
    path(
        "password_reset/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset.html",
            email_template_name="accounts/password_reset_email.html",
            subject_template_name="accounts/password_reset_subject.txt",
        ),
        name="password_reset",
    ),
    path(
        "password_reset/done/",
        auth_views.PasswordResetDoneView.as_view(template_name="accounts/password_reset_done.html"),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(template_name="accounts/password_reset_confirm.html"),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(template_name="accounts/password_reset_complete.html"),
        name="password_reset_complete",
    ),

    # Allauth social account URLs (Google OAuth)
    path("social/", include("allauth.socialaccount.urls")),
]
