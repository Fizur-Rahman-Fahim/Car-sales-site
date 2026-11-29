import hashlib

from rest_framework.throttling import SimpleRateThrottle


class AuthRateThrottle(SimpleRateThrottle):
    scope = "auth"

    def get_cache_key(self, request, view):
        client_ip = self.get_ident(request)
        email = ""
        if request.method == "POST":
            email = str(request.data.get("email", "")).strip().lower()
        identity = hashlib.sha256(f"{client_ip}:{email}".encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": identity}
