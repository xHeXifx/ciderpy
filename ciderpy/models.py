from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Artwork:
    """Artwork metadata for a track's album art.

    Attributes:
        url: Templated or direct URL to the artwork image. If the URL
            contains ``{w}x{h}``, use :meth:`sized_url` to fill it in.
        width: Native width of the artwork in pixels.
        height: Native height of the artwork in pixels.
        has_p3: Whether the artwork is encoded in the P3 color space.
    """

    url: str = ""
    width: int = 0
    height: int = 0
    has_p3: bool = False

    def sized_url(self, width: int, height: int) -> str:
        """Return the artwork URL with a specific pixel size filled in.

        Handles both the ``{w}x{h}`` template style and the
        ``600x600bb.png`` fixed-size style returned by different
        endpoints, falling back to the raw URL if neither pattern is
        found.

        Args:
            width: Desired width in pixels.
            height: Desired height in pixels.

        Returns:
            The artwork URL resized to the requested dimensions.
        """
        if "{w}x{h}" in self.url:
            return self.url.replace("{w}", str(width)).replace("{h}", str(height))

        replaced, count = re.subn(
            r"\d+x\d+(?=[a-zA-Z]{0,2}\.(?:png|jpg|jpeg)$)",
            f"{width}x{height}",
            self.url,
        )
        return replaced if count else self.url

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "Artwork":
        """Build an :class:`Artwork` from a raw Apple Music API dict."""
        data = data or {}
        return cls(
            url=data.get("url", ""),
            width=data.get("width", 0),
            height=data.get("height", 0),
            has_p3=data.get("hasP3", False),
        )


@dataclass(frozen=True)
class PlayParams:
    """Playback identifiers for the currently playing item.

    Attributes:
        id: Apple Music catalog/library identifier used for playback.
        kind: Item kind, e.g. ``"song"``.
        catalog_id: Catalog identifier, when the item is also in the
            user's library (present on library items).
        is_library: Whether this item is a library item rather than a
            pure catalog item.
        reporting: Whether playback reporting is enabled for this item.
        reporting_id: Identifier used for playback reporting.
    """

    id: str = ""
    kind: str = ""
    catalog_id: str | None = None
    is_library: bool = False
    reporting: bool = False
    reporting_id: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "PlayParams":
        """Build a :class:`PlayParams` from a raw Apple Music API dict."""
        data = data or {}
        return cls(
            id=data.get("id", ""),
            kind=data.get("kind", ""),
            catalog_id=data.get("catalogId"),
            is_library=data.get("isLibrary", False),
            reporting=data.get("reporting", False),
            reporting_id=data.get("reportingId"),
        )


@dataclass(frozen=True)
class NowPlaying:
    """The currently playing track, as returned by ``/now-playing``.

    This mirrors the Apple Music API "song" attributes object that
    Cider passes through, with common fields promoted to typed,
    ``snake_case`` attributes. Any field returned by the API that
    isn't explicitly modeled here is still available via :attr:`raw`.

    Attributes:
        name: Track title.
        artist_name: Primary artist name.
        album_name: Album title.
        genre_names: Genres associated with the track.
        duration_in_millis: Total track duration, in milliseconds.
        current_playback_time: Elapsed playback time, in seconds.
        remaining_time: Remaining playback time, in seconds.
        track_number: Track's position on its disc.
        disc_number: Disc number within the album.
        release_date: Release date string as returned by the API
            (format varies between ``YYYY-MM-DD`` and full ISO 8601
            depending on endpoint).
        content_rating: e.g. ``"explicit"``, ``"clean"``, or ``None``.
        has_lyrics: Whether lyrics are available for this track.
        in_favorites: Whether the track is marked as a favorite.
        in_library: Whether the track has been added to the user's
            library.
        shuffle_mode: ``0`` (off) or ``1`` (on).
        repeat_mode: ``0`` (off), ``1`` (repeat song), ``2`` (repeat all).
        url: Apple Music web URL for the track, if available.
        artwork: :class:`Artwork` metadata for the album art.
        play_params: :class:`PlayParams` playback identifiers.
        raw: The complete, unmodified dict returned by the API, for
            access to any field not explicitly modeled above.
    """

    name: str = ""
    artist_name: str = ""
    album_name: str = ""
    genre_names: list[str] = field(default_factory=list)
    duration_in_millis: int = 0
    current_playback_time: float = 0.0
    remaining_time: float = 0.0
    track_number: int = 0
    disc_number: int = 0
    release_date: str = ""
    content_rating: str | None = None
    has_lyrics: bool = False
    in_favorites: bool = False
    in_library: bool = False
    shuffle_mode: int = 0
    repeat_mode: int = 0
    url: str | None = None
    artwork: Artwork = field(default_factory=Artwork)
    play_params: PlayParams = field(default_factory=PlayParams)
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def duration_seconds(self) -> float:
        """Total track duration, in seconds."""
        return self.duration_in_millis / 1000

    @property
    def progress(self) -> float:
        """Playback progress as a fraction between 0.0 and 1.0."""
        total = self.duration_seconds
        if total <= 0:
            return 0.0
        return max(0.0, min(1.0, self.current_playback_time / total))

    @property
    def is_shuffling(self) -> bool:
        """Whether shuffle is currently enabled."""
        return self.shuffle_mode == 1

    @property
    def is_repeating(self) -> bool:
        """Whether any repeat mode (song or all) is currently enabled."""
        return self.repeat_mode != 0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NowPlaying":
        """Build a :class:`NowPlaying` from the ``info`` dict returned by
        the Cider ``/api/v1/playback/now-playing`` endpoint.

        Args:
            data: The raw ``info`` dictionary from the API response.

        Returns:
            A populated :class:`NowPlaying` instance. Unrecognized
            fields remain accessible via :attr:`raw`.
        """
        return cls(
            name=data.get("name", ""),
            artist_name=data.get("artistName", ""),
            album_name=data.get("albumName", ""),
            genre_names=list(data.get("genreNames", [])),
            duration_in_millis=data.get("durationInMillis", 0),
            current_playback_time=data.get("currentPlaybackTime", 0.0),
            remaining_time=data.get("remainingTime", 0.0),
            track_number=data.get("trackNumber", 0),
            disc_number=data.get("discNumber", 0),
            release_date=data.get("releaseDate", ""),
            content_rating=data.get("contentRating"),
            has_lyrics=data.get("hasLyrics", False),
            in_favorites=data.get("inFavorites", False),
            in_library=data.get("inLibrary", False),
            shuffle_mode=data.get("shuffleMode", 0),
            repeat_mode=data.get("repeatMode", 0),
            url=data.get("url"),
            artwork=Artwork.from_dict(data.get("artwork")),
            play_params=PlayParams.from_dict(data.get("playParams")),
            raw=data,
        )