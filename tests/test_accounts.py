"""Authentication and user access tests."""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse


@pytest.mark.django_db
def test_landing_page_at_root(client):
    """Test that root URL renders the public landing page."""
    response = client.get(reverse("root"))
    assert response.status_code == 200
    assert b"Beyond Net Worth" in response.content


@pytest.mark.django_db
def test_signup_view_success(client):
    """Test user signup and automatic session login via unified auth view."""
    url = reverse("signup")
    response = client.post(
        url,
        {
            "username": "ahmsuser",
            "email": "user@ahms.internal",
            "password1": "SecurePass123!@",
            "password2": "SecurePass123!@",
            "action": "signup",  # Specify action for unified view
        },
    )
    assert response.status_code == 302
    assert response.url == reverse("dashboard")
    assert User.objects.filter(username="ahmsuser").exists()


@pytest.mark.django_db
def test_login_and_logout_views(client):
    """Test standard login and logout flows via unified auth view."""
    user = User.objects.create_user(
        username="activeuser",
        email="active@ahms.internal",
        password="TestPassword123!",
    )

    # Login via unified auth view
    login_url = reverse("login")
    response = client.post(
        login_url,
        {
            "username": "activeuser",
            "password": "TestPassword123!",
        },
    )
    assert response.status_code == 302
    assert response.url == reverse("dashboard")

    # Logout
    logout_url = reverse("logout")
    logout_resp = client.post(logout_url)
    assert logout_resp.status_code == 302
    assert logout_resp.url == reverse("root")  # Logout redirects to unified auth view


@pytest.mark.django_db
def test_dashboard_requires_login(client):
    """Unauthenticated users must be redirected to login."""
    dashboard_url = reverse("dashboard")
    response = client.get(dashboard_url)
    assert response.status_code == 302
    assert reverse("login") in response.url


@pytest.mark.django_db
def test_password_reset_request(client, mailoutbox):
    """Test password reset initiates email dispatch."""
    User.objects.create_user(
        username="resetuser",
        email="reset@ahms.internal",
        password="Password123!",
    )
    reset_url = reverse("password_reset")
    response = client.post(reset_url, {"email": "reset@ahms.internal"})
    assert response.status_code == 302
    assert response.url == reverse("password_reset_done")
    assert len(mailoutbox) == 1
    assert "AHMS Password Reset Request" in mailoutbox[0].subject


@pytest.mark.django_db
def test_google_login_uses_localhost_redirect_uri(client):
    """Google OAuth on localhost:8000 sends the registered callback URI."""
    from allauth.socialaccount.models import SocialApp
    from django.contrib.sites.models import Site

    site, _ = Site.objects.get_or_create(id=1, defaults={"domain": "localhost:8000", "name": "AHMS"})
    app = SocialApp.objects.create(
        provider="google",
        name="Google",
        client_id="test-client-id.apps.googleusercontent.com",
        secret="test-secret",
    )
    app.sites.add(site)

    response = client.get(reverse("google_login"), HTTP_HOST="localhost:8000")
    assert response.status_code == 302
    location = response.headers["Location"]
    assert location.startswith("https://accounts.google.com/o/oauth2/v2/auth")
    assert "redirect_uri=http%3A%2F%2Flocalhost%3A8000%2Faccounts%2Fgoogle%2Flogin%2Fcallback%2F" in location


@pytest.mark.django_db
def test_google_login_canonicalizes_local_alias_host(client, settings, monkeypatch):
    """Google OAuth started on 127.0.0.1:8001 redirects to localhost:8000 when port 8000 is open."""
    settings.DEBUG = True
    monkeypatch.setattr("accounts.middleware.LocalOAuthHostMiddleware._port_8000_open", staticmethod(lambda: True))
    response = client.get(reverse("google_login"), HTTP_HOST="127.0.0.1:8001")
    assert response.status_code == 302
    assert response.headers["Location"] == "http://localhost:8000/accounts/google/login/"
