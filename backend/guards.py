"""Route decorator: 401 if not logged in, 403 if the role is not allowed."""

from collections.abc import Callable
from functools import wraps
from typing import Any

import jwt
from flask import g, request

from backend.database import get_session
from backend.errors import AuthenticationError, PermissionDeniedError
from backend.models import User
from backend.security import decode_token
from backend.services import auth as auth_service


# Reads the Bearer token and returns the matching user, or raises 401.
def _current_user() -> User:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthenticationError("Login required.")
    try:
        user_id = int(decode_token(token)["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise AuthenticationError("Invalid or expired token.")
    user = auth_service.get_user(get_session(), user_id)
    if user is None:
        raise AuthenticationError("Invalid or expired token.")
    return user


# Builds a decorator that only lets the listed roles through.
def require_roles(*roles: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    # Wraps one view function with the login and role checks.
    def decorator(view: Callable[..., Any]) -> Callable[..., Any]:
        # Runs the checks, then the view.
        @wraps(view)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            user = _current_user()
            if user.role not in roles:
                raise PermissionDeniedError("Your role is not allowed to do this.")
            g.current_user = user
            return view(*args, **kwargs)

        return wrapper

    return decorator
