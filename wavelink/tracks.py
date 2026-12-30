"""Copyright 2026 Evie. P. <evieepy@gmail.com>, PythonistaGuild

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Self, overload

from .enums import LoadResult
from .utils import ExtrasNamespace


if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from .types_.rest import LoadResultDataT, PlaylistResultDataT, TrackInfoRespT, TrackRespT
    from .types_.websocket import TrackT


class Album:
    """Container class representing Album data received via Lavalink.

    Attributes
    ----------
    name: str | None
        The album name. Could be ``None``.
    url: str | None
        The album url. Could be ``None``.
    """

    __slots__ = ("name", "url")

    def __init__(self, data: Mapping[Any, Any]) -> None:
        self.name: str | None = data.get("albumName")
        self.url: str | None = data.get("albumUrl")


class Artist:
    """Container class representing Artist data received via Lavalink.

    Attributes
    ----------
    url: str | None
        The artist url. Could be ``None``.
    artwork: str | None
        The artist artwork url. Could be ``None``.
    """

    __slots__ = ("artwork", "url")

    def __init__(self, data: Mapping[Any, Any]) -> None:
        self.url: str | None = data.get("artistUrl")
        self.artwork: str | None = data.get("artistArtworkUrl")


class Track:
    """The Wavelink Track object which represents all tracks in Wavelink 4.

    .. note::

        You should not construct this class manually.

    .. versionchanged:: 4.0.0

        This class was renamed from ``Playable``. The ``search`` method was removed, see: :meth:`~wavelink.Pool.search`.

        Equality now only checks the track encoding. Previously tracks with the same identifier were also equal.

    Supported Operations
    --------------------

    +------------+----------------------------------------+------------------------------------------------------+
    | Operation  | Usage(s)                               | Description                                          |
    +============+========================================+======================================================+
    | __str__    | ``str(track)``, ``f"{track}"``         | The title of this track.                             |
    +------------+----------------------------------------+------------------------------------------------------+
    | __repr__   | ``repr(track)``, ``f"{track!r}"``      | The official string representation of this track.    |
    +------------+----------------------------------------+------------------------------------------------------+
    | __bytes__  | ``bytes(track)``                       | The encoded track string as :class:`bytes`.          |
    +------------+----------------------------------------+------------------------------------------------------+
    | __hash__   | ``hash(track)``                        | The hash of the encoded track string.                |
    +------------+----------------------------------------+------------------------------------------------------+
    | __eq__     | ``track == other``, ``track != other`` | Whether this track is equal to another.              |
    +------------+----------------------------------------+------------------------------------------------------+
    | __len__    | ``len(track)``                         | The duration of this track in milliseconds.          |
    +------------+----------------------------------------+------------------------------------------------------+
    | __int__    | ``int(track)``                         | The starting position from Lavalink in milliseconds. |
    +------------+----------------------------------------+------------------------------------------------------+
    | __format__ | ``f"{track:id}"``                      | The identifier of this track.                        |
    +------------+----------------------------------------+------------------------------------------------------+
    |            | ``f"{track:uri}"``, ``f"{track:url}"`` | The URL to this track. Empty if there is no URL.     |
    +------------+----------------------------------------+------------------------------------------------------+
    |            | ``f"{track:b64}"``                     | The encoded track string.                            |
    +------------+----------------------------------------+------------------------------------------------------+
    |            | ``f"{track:time}"``                    | The duration. See: :meth:`.clock_length`.            |
    +------------+----------------------------------------+------------------------------------------------------+
    |            | ``f"{track:pos}"``                     | The starting position. See: :meth:`.clock_position`. |
    +------------+----------------------------------------+------------------------------------------------------+
    | __iadd__   | ``track += 5000``                      | Move :attr:`.start` forward in milliseconds.         |
    +------------+----------------------------------------+------------------------------------------------------+
    | __isub__   | ``track -= 5000``                      | Move :attr:`.start` backward in milliseconds.        |
    +------------+----------------------------------------+------------------------------------------------------+
    """

    __slots__ = (
        "_artwork_url",
        "_author",
        "_encoded",
        "_end",
        "_extras",
        "_identifier",
        "_isrc",
        "_length",
        "_playlist",
        "_plugin_info",
        "_position",
        "_seekable",
        "_source_name",
        "_start",
        "_stream",
        "_title",
        "_uri",
    )

    def __init__(self, data: TrackRespT | TrackT, *, playlist: Playlist | None = None) -> None:
        self._encoded: str = data["encoded"]

        info: TrackInfoRespT = data["info"]
        self._identifier = info["identifier"]
        self._seekable = info["isSeekable"]
        self._author = info["author"]
        self._length = info["length"]
        self._stream = info["isStream"]
        self._position = info["position"]
        self._title = info["title"]
        self._uri = info["uri"]
        self._artwork_url = info["artworkUrl"]
        self._isrc = info["isrc"]
        self._source_name = info["sourceName"]
        self._start = self._position
        self._end: int = self._length
        self._extras: ExtrasNamespace | Mapping[str, Any] = data["userData"]
        self._playlist = playlist
        self._plugin_info: Mapping[Any, Any] = data["pluginInfo"]

    def __repr__(self) -> str:
        return f"Track(identifier={self._identifier!r}, source={self._source_name!r}, stream={self._stream})"

    def __str__(self) -> str:
        return self._title

    def __bytes__(self) -> bytes:
        return self._encoded.encode("UTF-8")

    def __hash__(self) -> int:
        return hash(self._encoded)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Track):
            return NotImplemented

        return other._encoded == self._encoded

    def __len__(self) -> int:
        return self._length

    def __int__(self) -> int:
        return self._position

    def __format__(self, spec: str, /) -> str:
        if spec == "id":
            return self._identifier

        if spec in ("uri", "url"):
            return self._uri or ""

        if spec == "b64":
            return self._encoded

        if spec == "time":
            return self.clock_length()

        if spec == "pos":
            return self.clock_position()

        return self._title

    def __iadd__(self, other: int) -> Self:
        self._start = min(self._length, self._start + other)
        return self

    def __isub__(self, other: int) -> Self:
        self._start = max(0, self._start - other)
        return self

    @property
    def identifier(self) -> str:
        """Property returning the identifier of this track from its source.

        E.g. YouTube ID or Spotify ID.
        """
        return self._identifier

    @property
    def encoded(self) -> str:
        """Property returning the encoded track string from Lavalink."""
        return self._encoded

    @property
    def is_seekable(self) -> bool:
        """Property returning a bool whether this track can be used in seeking."""
        return self._seekable

    @property
    def author(self) -> str:
        """Property returning the name of the author of this track."""
        return self._author

    @property
    def length(self) -> int:
        """Property returning the tracks duration in milliseconds as an int."""
        return self._length

    @property
    def is_stream(self) -> bool:
        """Property returning a bool indicating whether this track is a stream."""
        return self._stream

    @property
    def position(self) -> int:
        """Property returning starting position of this track in milliseconds as an int."""
        return self._position

    @property
    def title(self) -> str:
        """Property returning the title/name of this track."""
        return self._title

    @property
    def uri(self) -> str | None:
        """Property returning the URL to this track. Could be ``None``."""
        return self._uri

    @property
    def artwork(self) -> str | None:
        """Property returning the URL of the artwork of this track. Could be ``None``."""
        return self._artwork_url

    @property
    def isrc(self) -> str | None:
        """Property returning the ISRC (International Standard Recording Code) of this track. Could be ``None``."""
        return self._isrc

    @property
    def source(self) -> str:
        """Property returning the source of this track as a ``str``.

        E.g. "spotify" or "youtube".
        """
        return self._source_name

    @property
    def start(self) -> int:
        """Property returning the position in milliseconds this track will start playing from.

        You can set this property with an :class:`int` in milliseconds, which is kept between ``0`` and the duration of
        the track.

        .. versionadded:: 4.0.0
        """
        return self._start

    @start.setter
    def start(self, value: int) -> None:
        self._start = max(0, min(self._length, value))

    @property
    def end(self) -> int:
        """Property returning the position in milliseconds this track will stop playing at.

        Defaults to the duration of the track.

        You can set this property with an :class:`int` in milliseconds, which is kept between ``1`` and the duration of
        the track. Setting this property to ``None`` will reset it to the duration of the track.

        .. versionadded:: 4.0.0
        """
        return self._end

    @end.setter
    def end(self, value: int | None) -> None:
        self._end = max(1, min(self._length, value)) if value is not None else self._length

    @property
    def extras(self) -> ExtrasNamespace:
        """Property returning a :class:`~wavelink.ExtrasNamespace` of extras for this :class:`~wavelink.Track`.

        You can set this property with a :class:`dict` of valid :class:`str` keys to any valid ``JSON`` value,
        or a :class:`~wavelink.ExtrasNamespace`.

        If a dict is passed, it will be converted into an :class:`~wavelink.ExtrasNamespace`,
        which can be converted back to a dict with ``dict(...)``. Additionally, you can also use list or tuple on
        :class:`~wavelink.ExtrasNamespace`.

        The extras dict will be sent to Lavalink as the ``userData`` field.

        Examples
        --------

        .. code:: python3

            track.extras = {"requester_id": 1234567890}

            # later...
            print(track.extras.requester_id)
            # or
            print(dict(track.extras)["requester_id"])
        """
        if not isinstance(self._extras, ExtrasNamespace):
            self._extras = ExtrasNamespace(self._extras)

        return self._extras

    @extras.setter
    def extras(self, value: ExtrasNamespace | Mapping[str, Any]) -> None:
        self._extras = value if isinstance(value, ExtrasNamespace) else ExtrasNamespace(value)

    @property
    def album(self) -> Album:
        """Property returning album data for this track. Only available when a plugin is used."""
        return Album(self._plugin_info)

    @property
    def artist(self) -> Artist:
        """Property returning artist data for this track. Only available when a plugin is used."""
        return Artist(self._plugin_info)

    @property
    def preview_url(self) -> str | None:
        """Property returning the preview URL for this track. Could be ``None``."""
        return self._plugin_info.get("previewUrl")

    @property
    def is_preview(self) -> bool | None:
        """Property returning a bool indicating if this track is a preview. Could be ``None`` if unknown."""
        return self._plugin_info.get("isPreview")

    @property
    def playlist(self) -> Playlist | None:
        """Property returning the :class:`~wavelink.Playlist` this track belongs to. Could be ``None``
        if this track is not a part of a playlist.
        """
        return self._playlist

    @property
    def plugin_info(self) -> Mapping[Any, Any]:
        """Property returning a read-only mapping of the additional track data provided by plugins. Could be empty.

        .. versionadded:: 4.0.0
        """
        return MappingProxyType(self._plugin_info)

    def hms(self, ms: int) -> tuple[int, int, int]:
        """Method which converts milliseconds into hours, minutes and seconds.

        .. versionadded:: 4.0.0

        Parameters
        ----------
        ms: int
            The time in milliseconds to convert.

        Returns
        -------
        tuple[int, int, int]
            A tuple of hours, minutes and seconds.
        """
        seconds, _ = divmod(ms, 1000)
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)

        return (hours, minutes, seconds)

    def clock_length(self) -> str:
        """Method which returns the duration of this track in the format ``HH:MM:SS``. E.g. ``"00:03:25"``.

        .. versionadded:: 4.0.0

        Returns
        -------
        str
            The formatted duration.
        """
        h, m, s = self.hms(self._length)
        return f"{h:02}:{m:02}:{s:02}"

    def clock_position(self) -> str:
        """Method which returns the starting position of this track in the format ``HH:MM:SS``. E.g. ``"00:03:25"``.

        .. note::

            This is the position received from Lavalink with the track and does not change while the track is playing. For
            the current position see: :attr:`~wavelink.Player.position`.

        .. versionadded:: 4.0.0

        Returns
        -------
        str
            The formatted starting position.
        """
        h, m, s = self.hms(self._position)
        return f"{h:02}:{m:02}:{s:02}"


class Search:
    """Class representing the result of a search received via :meth:`~wavelink.Pool.search` or :meth:`~wavelink.Node.search`.

    This class can be passed directly to :meth:`~wavelink.Player.play` and :meth:`~wavelink.Queue.put`.

    .. note::

        You should not construct this class manually.

    .. versionchanged:: 4.0.0

        This is now a class. Previously this was a union of either list[``Playable``] or ``Playlist``.

    Supported Operations
    --------------------

    +-------------+-------------------------------------+----------------------------------------------------+
    | Operation   | Usage(s)                            | Description                                        |
    +=============+=====================================+====================================================+
    | __repr__    | ``repr(search)``, ``f"{search!r}"`` | The official string representation of this search. |
    +-------------+-------------------------------------+----------------------------------------------------+
    | __bool__    | ``if search``, ``bool(search)``     | Bool check whether any tracks were found.          |
    +-------------+-------------------------------------+----------------------------------------------------+
    | __len__     | ``len(search)``                     | The amount of tracks found.                        |
    +-------------+-------------------------------------+----------------------------------------------------+
    | __iter__    | ``for track in search``             | Iterate over the tracks found.                     |
    +-------------+-------------------------------------+----------------------------------------------------+
    | __getitem__ | ``search[0]``, ``search[0:5]``      | Return a track, or a list of tracks, found.        |
    +-------------+-------------------------------------+----------------------------------------------------+
    """

    __slots__ = ("_first", "_playlist_info", "_query", "_result", "_tracks")

    def __init__(self, query: str | None = None, *, data: LoadResultDataT) -> None:
        self._query = query
        self._result: LoadResult = LoadResult(data["loadType"])
        self._first: Track | None = None
        self._tracks: list[Track] = []
        self._playlist_info: Playlist | None = None

        match data:
            case {"loadType": "track"}:
                track = Track(data=data["data"])
                self._tracks = [track]
                self._first = track
            case {"loadType": "search"}:
                self._tracks = [Track(data=d) for d in data["data"]]
                self._first = self._tracks[0]
            case {"loadType": "playlist"}:
                playlist = Playlist(data["data"])
                self._first = playlist.first
                self._tracks = playlist.tracks
                self._playlist_info = playlist
            case _:
                # NOTE: Covered at request + defaults
                pass

    def __repr__(self) -> str:
        return f"Search(query={self._query!r}, tracks={len(self._tracks)}, first={self._first})"

    def __iter__(self) -> Iterator[Track]:
        return iter(self._tracks)

    def __len__(self) -> int:
        return len(self._tracks)

    def __bool__(self) -> bool:
        return bool(self._tracks)

    @overload
    def __getitem__(self, index: int) -> Track: ...

    @overload
    def __getitem__(self, index: slice) -> list[Track]: ...

    def __getitem__(self, index: int | slice) -> Track | list[Track]:
        return self._tracks[index]

    @property
    def result(self) -> LoadResult:
        """Property returning the :class:`~wavelink.LoadResult` of this search. E.g. ``LoadResult.playlist``."""
        return self._result

    @property
    def tracks(self) -> list[Track]:
        """Property returning a list of every :class:`~wavelink.Track` found. Could be empty."""
        return self._tracks

    @property
    def first(self) -> Track | None:
        """Property returning the first :class:`~wavelink.Track` found. Could be ``None`` if no tracks were found.

        If the result is a playlist this will be the selected track of the playlist when available.
        """
        return self._first

    @property
    def playlist(self) -> Playlist | None:
        """Property returning the :class:`~wavelink.Playlist` of this search. Could be ``None``
        if the result is not a playlist.
        """
        return self._playlist_info


class PlaylistInfo:
    """The wavelink PlaylistInfo container class.

    It contains various information about the playlist but **does not** contain the tracks associated with this
    playlist.

    .. versionchanged:: 4.0.0

        The ``tracks`` attribute was removed.

    Attributes
    ----------
    name: str
        The name of this playlist.
    selected: int
        The index of the selected track from Lavalink. This is ``-1`` if no track is selected.
    type: str | None
        An optional ``str`` identifying the type of playlist this is. Only available when a plugin is used.
    url: str | None
        An optional ``str`` to the URL of this playlist. Only available when a plugin is used.
    artwork: str | None
        An optional ``str`` to the artwork of this playlist. Only available when a plugin is used.
    author: str | None
        An optional ``str`` of the author of this playlist. Only available when a plugin is used.
    """

    __slots__ = ("_info", "_raw", "artwork", "author", "name", "selected", "type", "url")

    def __init__(self, data: PlaylistResultDataT) -> None:
        self._raw = data
        self._info = data["info"]
        self.name: str = self._info["name"]
        self.selected: int = self._info["selectedTrack"]

        plugin: Mapping[Any, Any] = data["pluginInfo"]
        self.type: str | None = plugin.get("type")
        self.url: str | None = plugin.get("url")
        self.artwork: str | None = plugin.get("artworkUrl")
        self.author: str | None = plugin.get("author")

    @property
    def info(self) -> Mapping[str, object]:
        """Property returning a read-only mapping of the playlist info received from Lavalink.

        .. versionadded:: 4.0.0
        """
        return MappingProxyType(self._info)


class Playlist(PlaylistInfo):
    """The wavelink Playlist container class.

    It contains various information about the playlist and a list of :class:`~wavelink.Track`.
    See: :attr:`.Search.playlist` and :attr:`.Track.playlist`.

    .. warning::

        You should not instantiate this class manually, use :meth:`~wavelink.Pool.search` instead.

    .. versionchanged:: 4.0.0

        This class no longer supports operations. E.g. ``len(playlist)`` or ``playlist[0]``. Use the ``tracks`` attribute
        instead.

        The ``extras`` property and the ``pop`` and ``track_extras`` methods were removed.

    Attributes
    ----------
    name: str
        The name of this playlist.
    selected: int
        The index of the selected track from Lavalink. This is ``-1`` if no track is selected.
    tracks: list[:class:`~wavelink.Track`]
        A list of :class:`~wavelink.Track` contained in this playlist.
    first: :class:`~wavelink.Track`
        The selected track of this playlist, or the first track if no track is selected.
    type: str | None
        An optional ``str`` identifying the type of playlist this is. Only available when a plugin is used.
    url: str | None
        An optional ``str`` to the URL of this playlist. Only available when a plugin is used.
    artwork: str | None
        An optional ``str`` to the artwork of this playlist. Only available when a plugin is used.
    author: str | None
        An optional ``str`` of the author of this playlist. Only available when a plugin is used.
    """

    __slots__ = ("first", "tracks")

    def __init__(self, data: PlaylistResultDataT) -> None:
        super().__init__(data)
        self.tracks: list[Track] = [Track(d, playlist=self) for d in data["tracks"]]
        self.first = self.tracks[max(self.selected, 0)]
