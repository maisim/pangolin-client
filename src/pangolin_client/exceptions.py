from __future__ import annotations


class PangolinAPIError(Exception):
    """
    Raised when the Pangolin API returns a non-2xx response.
    """

    def __init__(self, status_code: int, message: str, body: object = None) -> None:
        self.status_code = status_code
        self.message = message
        self.body = body
        super().__init__(f"HTTP {status_code}: {message}")


class PangolinNotFoundError(PangolinAPIError):
    """
    Raised on HTTP 404.
    """


class PangolinAuthError(PangolinAPIError):
    """
    Raised on HTTP 401 / 403.
    """
