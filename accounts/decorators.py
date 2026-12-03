from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import User


def role_required(*roles):
    """Allow the view only to logged-in users having one of `roles`.

    Anonymous users are sent to the login page; logged-in users with another
    role get HTTP 403. Superusers are treated as managers.
    """

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            user = request.user
            if user.role in roles or (user.is_superuser and User.Role.MANAGER in roles):
                return view(request, *args, **kwargs)
            raise PermissionDenied("Accès réservé : " + ", ".join(User.Role(r).label for r in roles))

        return wrapper

    return decorator


def client_required(view):
    return role_required(*User.CLIENT_ROLES)(view)
