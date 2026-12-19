"""Login and user lookup."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.errors import AuthenticationError, ConflictError, ValidationFailedError
from backend.models import User
from backend.security import create_access_token, hash_password, verify_password
from backend.services.validation import json_object, text_field

ROLES = ("owner", "staff")
# Checked when the email is unknown, so a miss takes as long as a wrong password.
_DUMMY_HASH = hash_password("not-a-real-password")


# Returns the user with this ID, or None.
def get_user(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


# Checks email and password; returns (token, user) or raises 401 with one generic message.
def login(session: Session, body: object) -> tuple[str, User]:
    data = json_object(body)
    email = text_field(data, "email", 120).lower()
    password = text_field(data, "password", 72)
    user = session.scalar(select(User).where(User.email == email))
    stored = user.password_hash if user else _DUMMY_HASH
    if not verify_password(password, stored) or user is None:
        raise AuthenticationError("Invalid email or password.")
    return create_access_token(user.id, user.role), user


# Creates a user (used by the create-user command); 409 if the email exists.
def create_user(session: Session, email: str, password: str, role: str) -> User:
    if role not in ROLES:
        raise ValidationFailedError(f"role must be one of: {', '.join(ROLES)}.")
    if len(password) < 8:
        raise ValidationFailedError("Password must be at least 8 characters.")
    user = User(email=email.strip().lower(), password_hash=hash_password(password), role=role)
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ConflictError("A user with this email already exists.")
    return user
