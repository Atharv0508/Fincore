class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.code
        super().__init__(self.message)


class BadRequestError(AppError):
    status_code = 400
    code = "bad_request"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class WebhookSignatureInvalid(AppError):
    status_code = 400
    code = "invalid_signature"


class UpstreamError(AppError):
    status_code = 502  # non-2xx makes PayPal retry the webhook later
    code = "upstream_error"


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


class NotConfiguredError(AppError):
    status_code = 503
    code = "not_configured"


class RateLimitError(AppError):
    status_code = 429
    code = "rate_limited"


class EmailNotVerifiedError(AppError):
    status_code = 403
    code = "email_not_verified"
