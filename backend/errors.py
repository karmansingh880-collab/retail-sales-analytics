"""Small domain errors raised by services; one handler maps them to HTTP codes."""


class DomainError(Exception):
    """Base class for every error a service raises on purpose."""


class InvalidRequestError(DomainError):
    """The request is malformed: bad JSON, wrong type, unparseable date (HTTP 400)."""


class AuthenticationError(DomainError):
    """Not logged in or bad credentials (HTTP 401)."""


class PermissionDeniedError(DomainError):
    """Logged in, but the role is not allowed (HTTP 403)."""


class NotFoundError(DomainError):
    """The thing does not exist (HTTP 404)."""


class ConflictError(DomainError):
    """The request clashes with existing data (HTTP 409)."""


class ValidationFailedError(DomainError):
    """The request is well-formed but breaks a field rule (HTTP 422)."""
