"""Development middleware to keep Google OAuth on the registered localhost:8000 origin."""

import socket
from django.conf import settings
from django.shortcuts import redirect


class LocalOAuthHostMiddleware:
    """Redirect local dev Google OAuth starts to localhost:8000 when available.

    Google Cloud OAuth strictly matches redirect_uri against registered origins
    (e.g., http://localhost:8000/accounts/google/login/callback/). Accessing the
    app via 127.0.0.1 or port 8001 causes redirect_uri_mismatch unless OAuth
    starts on localhost:8000 before allauth writes session/state cookies.
    """

    LOCAL_ALIAS_HOSTS = {"127.0.0.1:8000", "127.0.0.1:8001", "localhost:8001"}
    CANONICAL_HOST = "localhost:8000"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            settings.DEBUG
            and request.path.rstrip("/") == "/accounts/google/login"
            and request.get_host() in self.LOCAL_ALIAS_HOSTS
            and self._port_8000_open()
        ):
            qs = request.META.get("QUERY_STRING")
            target = f"http://{self.CANONICAL_HOST}{request.path}"
            if qs:
                target = f"{target}?{qs}"
            return redirect(target)

        return self.get_response(request)

    @staticmethod
    def _port_8000_open() -> bool:
        try:
            with socket.create_connection(("127.0.0.1", 8000), timeout=0.2):
                return True
        except OSError:
            return False
