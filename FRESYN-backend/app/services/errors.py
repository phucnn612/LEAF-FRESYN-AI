"""Business failures; HTTP status mapping lives at the API boundary."""


class ServiceError(ValueError):
    def __init__(self, code: str, message: str, details=None):
        self.code = code
        self.message = message
        self.details = details
        super().__init__(message)
