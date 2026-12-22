import threading

_local = threading.local()


def get_current_user():
    """Read the acting user lazily. DRF authenticates JWT requests inside
    the view (not in Django middleware), but it writes the resolved user
    back onto the underlying request object before the view body runs, so
    reading request.user here (at signal-fire time, i.e. during the view)
    picks up JWT users too, not just session-authenticated ones."""
    request = getattr(_local, 'request', None)
    if request is None:
        return None
    user = getattr(request, 'user', None)
    if user is None or not getattr(user, 'is_authenticated', False):
        return None
    return user


class CurrentUserMiddleware:
    """Stashes the request in a thread-local so signal handlers (which have
    no request context) can attribute audit-log entries to the acting user."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _local.request = request
        try:
            return self.get_response(request)
        finally:
            _local.request = None
