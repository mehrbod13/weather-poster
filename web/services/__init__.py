"""Service layer shared exception and helpers for the web dashboard."""

from __future__ import annotations


class ServiceError(Exception):
    """Domain error carrying an HTTP status code and user-facing message."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
