class DomainError(Exception):
    status_code: int = 400

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class NotFoundError(DomainError):
    status_code = 404


class ForbiddenError(DomainError):
    status_code = 403


class ConflictError(DomainError):
    status_code = 409


class ValidationError(DomainError):
    status_code = 400


class PayloadTooLargeError(DomainError):
    status_code = 413
