from __future__ import annotations

from typing import Any

import requests

from .exceptions import CiderAPIError, CiderConnectionError, CiderUnauthenticated
from .models import NowPlaying

__all__ = ["Cider"]


class Cider:
    """Client for a locally running Cider instance's RPC API.

    Args:
        base_url: Base URL of the Cider RPC server, including scheme
            and port. Defaults to ``http://127.0.0.1:10767``. Use
            ``http://[::1]:10767`` if IPv4 is disabled on your system.
        api_key: The app token from Cider's
            **Settings -> Connectivity -> Manage External Application
            Access to Cider** menu. Not required if authentication has
            been disabled in Cider's settings.
        timeout: Timeout, in seconds, applied to every request made by
            this client. Defaults to 5 seconds.

    Raises:
        CiderConnectionError: If the Cider RPC server can't be reached
            at ``base_url`` when the client is constructed.
    """

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:10767",
        api_key: str | None = None,
        timeout: float = 5.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.api_key = api_key
        self._session = requests.Session()

        if api_key:
            self._session.headers.update(
                {
                    "apptoken": api_key,
                    "Accept": "application/json",
                }
            )

        self._get_raw("/api/v1/playback/active", expect_ok=(200, 204))


    def _handle_response(self, res: requests.Response) -> dict[str, Any] | None:
        """Translate an HTTP response into a parsed body or an exception.

        Args:
            res: The response returned by ``requests``.

        Returns:
            The parsed JSON body, or ``None`` for a ``204 No Content``
            response.

        Raises:
            CiderUnauthenticated: If the request was rejected for an
                invalid or missing API token (HTTP 403).
            CiderAPIError: For any other non-success status code, or
                if a ``200`` response didn't contain valid JSON.
        """
        if res.status_code == 403:
            raise CiderUnauthenticated(
                f"Cider API authentication failed for {res.url!r}. "
                f"Check that the api_key matches the token in Cider's "
                f"Connectivity settings.\n{res.text}"
            )

        if res.status_code not in (200, 204):
            raise CiderAPIError(
                f"Cider API request to {res.url!r} failed with "
                f"{res.status_code}: {res.text}",
                status_code=res.status_code,
            )

        if res.status_code == 204 or not res.content:
            return None

        try:
            return res.json()
        except ValueError as exc:
            raise CiderAPIError(
                f"Cider API returned a non-JSON response for {res.url!r}: "
                f"{res.text[:200]!r}",
                status_code=res.status_code,
            ) from exc

    def _get_raw(
        self, endpoint: str, expect_ok: tuple[int, ...] = (200, 204)
    ) -> dict[str, Any] | None:
        """Perform a bare GET used only for the startup connectivity check."""
        try:
            res = self._session.get(f"{self.base_url}{endpoint}", timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            raise CiderConnectionError(
                f"Could not reach Cider at {self.base_url!r}. Is Cider "
                f"running and is the RPC server enabled?\n{exc}"
            ) from exc

        if res.status_code not in expect_ok:
            raise CiderConnectionError(
                f"Cider RPC server at {self.base_url!r} responded "
                f"unexpectedly during startup check: "
                f"{res.status_code} | {res.text}"
            )
        return self._handle_response(res)

    def _get(self, endpoint: str) -> dict[str, Any] | None:
        """Perform a GET request against the Cider API.

        Args:
            endpoint: Path relative to ``base_url``, e.g.
                ``"/api/v1/playback/now-playing"``.

        Returns:
            The parsed JSON response body, or ``None`` for 204 responses.

        Raises:
            CiderConnectionError: If the request couldn't be sent (e.g.
                Cider was closed, or the network is unreachable).
            CiderUnauthenticated: If the API token was rejected.
            CiderAPIError: For any other API-level failure.
        """
        try:
            res = self._session.get(f"{self.base_url}{endpoint}", timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            raise CiderConnectionError(
                f"Request to {endpoint!r} failed: {exc}"
            ) from exc
        return self._handle_response(res)

    def _post(self, endpoint: str, data: dict[str, Any] | None = None) -> dict[str, Any] | None:
        """Perform a POST request against the Cider API.

        Args:
            endpoint: Path relative to ``base_url``, e.g.
                ``"/api/v1/playback/play"``.
            data: JSON-serializable request body, if any.

        Returns:
            The parsed JSON response body, or ``None`` for 204 responses.

        Raises:
            CiderConnectionError: If the request couldn't be sent.
            CiderUnauthenticated: If the API token was rejected.
            CiderAPIError: For any other API-level failure.
        """
        try:
            res = self._session.post(
                f"{self.base_url}{endpoint}", json=data, timeout=self.timeout
            )
        except requests.exceptions.RequestException as exc:
            raise CiderConnectionError(
                f"Request to {endpoint!r} failed: {exc}"
            ) from exc
        return self._handle_response(res)

    @staticmethod
    def _require_ok(payload: dict[str, Any] | None, endpoint: str) -> dict[str, Any]:
        """Validate that a response body has ``status: "ok"`` and return it."""
        if not payload or payload.get("status") != "ok":
            raise CiderAPIError(f"{endpoint!r} returned an unexpected payload: {payload}")
        return payload


    @property
    def is_playing(self) -> bool:
        """Whether a track is currently playing.

        Raises:
            CiderAPIError: If the API response is malformed.
        """
        payload = self._require_ok(
            self._get("/api/v1/playback/is-playing"), "/api/v1/playback/is-playing"
        )
        return payload.get("is_playing", False)

    @property
    def now_playing(self) -> NowPlaying:
        """The currently playing track, as a typed :class:`NowPlaying`.

        Returns:
            A :class:`~cider_pkg.models.NowPlaying` instance. Any field
            not explicitly modeled is still available via
            ``now_playing.raw``.

        Raises:
            CiderAPIError: If the API response is malformed.
        """
        payload = self._require_ok(
            self._get("/api/v1/playback/now-playing"), "/api/v1/playback/now-playing"
        )
        return NowPlaying.from_dict(payload.get("info", {}))

    @property
    def repeat_mode(self) -> int:
        """Current repeat mode: ``0`` off, ``1`` repeat song, ``2`` repeat all."""
        payload = self._require_ok(
            self._get("/api/v1/playback/repeat-mode"), "/api/v1/playback/repeat-mode"
        )
        return payload.get("value", 0)

    @property
    def shuffle_mode(self) -> int:
        """Current shuffle mode: ``0`` off, ``1`` on."""
        payload = self._require_ok(
            self._get("/api/v1/playback/shuffle-mode"), "/api/v1/playback/shuffle-mode"
        )
        return payload.get("value", 0)

    @property
    def volume(self) -> float:
        """Current playback volume, between ``0`` (muted) and ``1`` (full)."""
        payload = self._require_ok(
            self._get("/api/v1/playback/volume"), "/api/v1/playback/volume"
        )
        return payload.get("volume", 0.0)

    @property
    def autoplay(self) -> bool:
        """Whether autoplay is currently enabled."""
        payload = self._require_ok(
            self._get("/api/v1/playback/autoplay"), "/api/v1/playback/autoplay"
        )
        return payload.get("value", False)


    def play(self) -> None:
        """Resume playback of the current item."""
        self._post("/api/v1/playback/play")

    def pause(self) -> None:
        """Pause the currently playing item. No-op if already paused."""
        self._post("/api/v1/playback/pause")

    def toggle_playback(self) -> None:
        """Toggle between play and pause."""
        self._post("/api/v1/playback/playpause")

    def stop_playback(self) -> None:
        """Stop playback and clear the current item, keeping the queue."""
        self._post("/api/v1/playback/stop")

    def skip_playback(self) -> None:
        """Skip to the next item in the queue."""
        self._post("/api/v1/playback/next")

    def previous_playback(self) -> None:
        """Go back to the previously played item."""
        self._post("/api/v1/playback/previous")

    def clear_queue(self) -> None:
        """Remove all items from the playback queue."""
        self._post("/api/v1/playback/queue/clear-queue")

    def seek(self, seconds: float) -> None:
        """Seek to a specific position in the currently playing item.

        Args:
            seconds: Position to seek to, in seconds. Note that
                :attr:`NowPlaying.duration_in_millis` is in
                milliseconds and must be divided by 1000 first.
        """
        self._post("/api/v1/playback/seek", data={"position": seconds})

    def set_volume(self, volume: float) -> None:
        """Set the playback volume.

        Args:
            volume: A value between ``0`` (muted) and ``1`` (full volume).

        Raises:
            ValueError: If ``volume`` is outside the ``0``-``1`` range.
        """
        if not 0 <= volume <= 1:
            raise ValueError("volume must be between 0 (muted) and 1 (full volume)")
        self._post("/api/v1/playback/volume", data={"volume": volume})

    def toggle_repeat(self) -> None:
        """Cycle repeat mode: repeat song -> repeat all -> off."""
        self._post("/api/v1/playback/toggle-repeat")

    def toggle_shuffle(self) -> None:
        """Toggle shuffle on or off."""
        self._post("/api/v1/playback/toggle-shuffle")

    def toggle_autoplay(self) -> None:
        """Toggle autoplay on or off."""
        self._post("/api/v1/playback/toggle-autoplay")

    def add_to_library(self) -> None:
        """Add the currently playing item to the user's library."""
        self._post("/api/v1/playback/add-to-library")

    def set_rating(self, rating: int) -> None:
        """Rate the currently playing item.

        Args:
            rating: ``-1`` for dislike, ``0`` to clear the rating, or
                ``1`` for like.

        Raises:
            ValueError: If ``rating`` isn't one of ``-1``, ``0``, ``1``.
        """
        if rating not in (-1, 0, 1):
            raise ValueError("rating must be -1 (dislike), 0 (unset), or 1 (like)")
        self._post("/api/v1/playback/set-rating", data={"rating": rating})

    def close(self) -> None:
        """Close the underlying HTTP session."""
        self._session.close()

    def __enter__(self) -> "Cider":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"Cider(base_url={self.base_url!r})"