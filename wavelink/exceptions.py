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

from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from .types_.rest import ErrorRespT, TrackExceptionT


__all__ = (
    "HTTPException",
    "InvalidPlayerState",
    "InvalidTrackError",
    "LavalinkError",
    "NodeDisconnectedError",
    "NodeError",
    "NodeNotFound",
    "PlayerError",
    "PoolClosedError",
    "TrackException",
    "WavelinkException",
)


class WavelinkException(Exception):
    """Base wavelink Exception class.

    All wavelink exceptions derive from this exception.
    """


class HTTPException(WavelinkException):
    """Exception raised when an HTTP request to Lavalink fails.

    This exception is raised when Lavalink responds with a server error or without any information about the error. In other
    cases :exc:`~wavelink.LavalinkError` is raised instead.

    Attributes
    ----------
    status: int
        The HTTP response code received from Lavalink. E.g. ``500``.
    """

    def __init__(self, msg: str = "", /, *, status: int) -> None:
        super().__init__(msg or "")
        self.status = status


class LavalinkError(WavelinkException):
    """Exception raised when Lavalink returns an error response.

    .. versionchanged:: 4.0.0

        This exception was renamed from ``LavalinkException``. Added the ``message`` attribute.

    Attributes
    ----------
    timestamp: int
        Unix timestamp in milliseconds, when the error occurred.
    status: int
        The HTTP response code received from Lavalink. E.g. ``400`` or ``404``.
    error: str
        The HTTP status code message. E.g. ``Not Found``.
    trace: str | None
        The stack trace of the error. Could be ``None``.
    message: str
        The error message received from Lavalink.
    path: str
        The path of the request which failed.
    """

    def __init__(self, msg: str = "", /, *, data: ErrorRespT) -> None:
        super().__init__(f"{msg or data['error']}: {data}")
        self.timestamp = data["timestamp"]
        self.status = data["status"]
        self.error = data["error"]
        self.trace = data.get("trace")
        self.message = data["message"]
        self.path = data["path"]


class NodeError(WavelinkException):
    """Base exception for :class:`~wavelink.Node` related errors.

    This exception is also raised when trying to connect a :class:`~wavelink.Node` which is already connected, or when
    adding a :class:`~wavelink.Node` to a :class:`~wavelink.Pool` with an identifier that is already in use.

    .. versionchanged:: 4.0.0

        This exception was renamed from ``NodeException`` and no longer has a ``status`` attribute. When a request fails
        :exc:`~wavelink.HTTPException` or :exc:`~wavelink.LavalinkError` is raised instead.
    """


class NodeDisconnectedError(NodeError):
    """Exception raised when a :class:`~wavelink.Node` is used which is not currently connected.

    This exception is also raised when a :class:`~wavelink.Node` was unable to reconnect and has no attempts remaining.
    """


class NodeNotFound(NodeError):
    """Exception raised when a :class:`~wavelink.Node` was not provided and could not be found.

    This exception may be raised when constructing a :class:`~wavelink.Player` or searching with a :class:`~wavelink.Pool`
    which has no available nodes.

    .. versionchanged:: 4.0.0

        This exception was renamed from ``InvalidNodeException``.
    """


class PlayerError(WavelinkException):
    """Base exception for :class:`~wavelink.Player` related errors."""


class InvalidPlayerState(PlayerError):
    """Exception raised when a :class:`~wavelink.Player` tries to connect to an invalid channel, or is used while it is not
    connected to a voice channel.

    .. versionchanged:: 4.0.0

        This exception was renamed from ``InvalidChannelStateException``.
    """


class InvalidTrackError(PlayerError):
    """Exception raised when a :class:`~wavelink.Player` could not find a track to play. E.g. when a
    :class:`~wavelink.Search` is empty.
    """


class PoolClosedError(WavelinkException):
    """Exception raised when trying to add or create a :class:`~wavelink.Node` on a :class:`~wavelink.Pool` which is closing
    or has already been closed.
    """


class TrackException(WavelinkException):
    """Exception raised when an error occurred loading tracks via Lavalink.

    This exception is also received in the :func:`on_wavelink_track_exception` event, when an exception occurs while playing
    a track.

    .. versionchanged:: 4.0.0

        This exception was renamed from ``LavalinkLoadException``.

        The ``error`` attribute was renamed to ``message``. Added the ``trace`` attribute.

    Attributes
    ----------
    message: str | None
        The error message from Lavalink. Could be ``None``.
    severity: Literal["common", "suspicious", "fault"]
        The severity of this error sent via Lavalink.
    cause: str
        The cause of this error sent via Lavalink.
    trace: str | None
        The full stack trace of the cause. Could be ``None``.
    """

    def __init__(self, msg: str = "", /, *, data: TrackExceptionT) -> None:
        super().__init__(msg or data["message"] or data["cause"])
        self.message = data["message"]
        self.severity = data["severity"]
        self.cause = data["cause"]
        self.trace = data.get("causeStackTrace")
