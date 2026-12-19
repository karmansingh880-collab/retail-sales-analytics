"""Turns domain errors and unexpected errors into JSON responses."""

from flask import Flask, current_app, jsonify
from flask.typing import ResponseReturnValue
from werkzeug.exceptions import HTTPException

from backend.errors import (
    AuthenticationError,
    ConflictError,
    DomainError,
    InvalidRequestError,
    NotFoundError,
    PermissionDeniedError,
    ValidationFailedError,
)

STATUS_BY_ERROR: list[tuple[type[DomainError], int, str]] = [
    (InvalidRequestError, 400, "Bad Request"),
    (AuthenticationError, 401, "Unauthorized"),
    (PermissionDeniedError, 403, "Forbidden"),
    (NotFoundError, 404, "Not Found"),
    (ConflictError, 409, "Conflict"),
    (ValidationFailedError, 422, "Unprocessable Entity"),
]


# Maps a domain error to its status code and an {"error", "message"} body.
def handle_domain_error(error: DomainError) -> ResponseReturnValue:
    for kind, code, name in STATUS_BY_ERROR:
        if isinstance(error, kind):
            return jsonify({"error": name, "message": str(error)}), code
    return jsonify({"error": "Bad Request", "message": str(error)}), 400


# Keeps Flask's own errors (404 route, 405) in the same JSON shape.
def handle_http_error(error: HTTPException) -> ResponseReturnValue:
    return jsonify({"error": error.name, "message": error.description}), error.code or 500


# Hides the details of unexpected errors from the client.
def handle_unexpected_error(error: Exception) -> ResponseReturnValue:
    current_app.logger.exception("Unhandled error")
    return jsonify({"error": "Internal Server Error", "message": "Something went wrong."}), 500


# Registers all handlers on the app.
def register_error_handlers(app: Flask) -> None:
    app.register_error_handler(DomainError, handle_domain_error)
    app.register_error_handler(HTTPException, handle_http_error)
    app.register_error_handler(Exception, handle_unexpected_error)
