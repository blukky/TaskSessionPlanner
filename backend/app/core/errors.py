from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class AppError(Exception):
    error_code: str
    message: str
    details: dict[str, Any] | None = None
    status_code: int = 400


class ValidationError(AppError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            error_code="VALIDATION_ERROR",
            message=message,
            details=details,
            status_code=422,
        )


class NotFoundError(AppError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(error_code="NOT_FOUND", message=message, details=details, status_code=404)


class SecurityError(AppError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            error_code="SECURITY_VALIDATION_ERROR",
            message=message,
            details=details,
            status_code=400,
        )


class ConflictError(AppError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(error_code="CONFLICT", message=message, details=details, status_code=409)
