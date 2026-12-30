class AppError(Exception):
    """A business failure. The API turns it into an HTTP response."""

    status = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotAllowed(AppError):
    status = 403


class SignInFailed(AppError):
    status = 401


class NotFound(AppError):
    status = 404


class Conflict(AppError):
    status = 409


class TooManyTries(AppError):
    status = 429
