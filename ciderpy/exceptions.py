from __future__ import annotations


class CiderError(Exception):
    """Base class for all errors raised by this package."""


class CiderConnectionError(CiderError):
    """Raised when the Cider RPC server can't be reached at all.

    This covers connection refused, DNS failures, and timeouts -
    situations where Cider is likely not running, the wrong
    host/port was configured, or the network is unreachable.
    """


class CiderUnauthenticated(CiderError):
    """Raised when a request is rejected for lacking a valid API token.

    Check that ``api_key`` was passed to :class:`~cider_pkg.cider.Cider`
    and matches the token shown in Cider's
    **Settings -> Connectivity -> Manage External Application Access**.
    """


class CiderAPIError(CiderError):
    """Raised when Cider responds with an unexpected status code or body."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code