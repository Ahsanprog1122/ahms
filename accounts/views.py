"""accounts views for signup, login, dashboard, and account settings."""

from django.contrib import messages
from django.contrib.auth import login as auth_login, authenticate
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib.auth.forms import AuthenticationForm
from .forms import SignUpForm


def auth_view(request):
    """Unified authentication view handling both login and signup."""
    if request.user.is_authenticated:
        return redirect("dashboard")

    # Determine active tab from request (GET param, route name, or default to login)
    default_tab = 'signup' if (request.resolver_match and request.resolver_match.url_name == 'signup') else 'login'
    active_tab = request.GET.get('tab', default_tab)
    if active_tab not in ('login', 'signup'):
        active_tab = default_tab

    form = SignUpForm()
    login_form = AuthenticationForm()

    if request.method == "POST":
        action = request.POST.get('action', 'login')

        if action == 'signup':
            form = SignUpForm(request.POST)
            if form.is_valid():
                user = form.save()
                # Set the backend for login since we have multiple backends
                user.backend = 'django.contrib.auth.backends.ModelBackend'
                auth_login(request, user)
                messages.success(request, f"Welcome to WealthWatch, {user.username}! Your account has been created.")
                return redirect("dashboard")
            active_tab = 'signup'
        else:
            # Handle login - Django's AuthenticationForm expects 'username' and 'password'
            login_form = AuthenticationForm(request, data=request.POST)
            if login_form.is_valid():
                user = login_form.get_user()
                auth_login(request, user)
                messages.success(request, f"Welcome back, {user.username}!")
                return redirect("dashboard")
            # Preserve login tab with errors
            active_tab = 'login'

    context = {
        'form': form,
        'login_form': login_form,
        'active_tab': active_tab,
    }
    return render(request, "accounts/signup.html", context)


@login_required
def dashboard_view(request):
    """Placeholder user dashboard."""
    return render(request, "accounts/dashboard.html", {"user": request.user})
