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

from typing import TYPE_CHECKING, Any, ClassVar

from .enums import TrackEndReason
from .exceptions import TrackException
from .tracks import Track


if TYPE_CHECKING:
    from ._lib import Guild
    from .data import StatsData
    from .node import Node
    from .types_.websocket import (
        PlayerUpdateMsgT,
        ReadyMsgT,
        TrackEndEventT,
        TrackEndReasonT,
        TrackExceptionEventT,
        TrackStartEventT,
        TrackStuckEventT,
        WebSocketClosedEventT,
    )


__all__ = (
    "EventT",
    "NodeReadyPayload",
    "NodeStatsPayload",
    "PlayerUpdatePayload",
    "TrackEndPayload",
    "TrackExceptionPayload",
    "TrackStartPayload",
    "TrackStuckPayload",
    "WebsocketClosedPayload",
    "_BasePayload",
)


type EventT = (
    TrackEndPayload
    | TrackExceptionPayload
    | TrackStartPayload
    | TrackStuckPayload
    | WebsocketClosedPayload
    | PlayerUpdatePayload
    | NodeStatsPayload
    | NodeReadyPayload
)


class _BasePayload:
    __slots__ = ()

    _event_name: ClassVar[str | None] = None
    _registry: ClassVar[dict[str, type]] = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)

        if cls._event_name is not None:
            cls._registry[cls._event_name] = cls


class _BaseTrackPayload(_BasePayload):
    __slots__ = ("guild", "node", "player", "track")

    def __init__(
        self,
        node: Node,
        *,
        data: TrackStartEventT | TrackEndEventT | TrackStuckEventT | TrackExceptionEventT,
    ) -> None:
        super().__init__()

        self.node = node
        self.track = Track(data=data["track"])
        self.player = node.get_player(int(data["guildId"]))
        self.guild: Guild | None = self.player._guild if self.player else None


class TrackStartPayload(_BaseTrackPayload):
    """Payload received in the :func:`on_wavelink_track_start` event.

    .. versionchanged:: 4.0.0

        This class was renamed from ``TrackStartEventPayload``.

        Added the ``node`` and ``guild`` attributes.

        The ``original`` attribute was removed. Use ``Track.extras`` to attach additional data to a track instead.

    Attributes
    ----------
    node: :class:`~wavelink.Node`
        The node that the event pertains to.
    player: :class:`~wavelink.Player` | None
        The player associated with this event. Could be ``None``.
    guild: :class:`discord.Guild` | None
        The guild associated with this event. Could be ``None``.
    track: :class:`~wavelink.Track`
        The track received from Lavalink regarding this event.
    """

    _event_name = "track_start"
    __slots__ = ()


class TrackEndPayload(_BaseTrackPayload):
    """Payload received in the :func:`on_wavelink_track_end` event.

    .. versionchanged:: 4.0.0

        This class was renamed from ``TrackEndEventPayload``.

        Added the ``node`` and ``guild`` attributes.

        The ``reason`` attribute is now a :class:`~wavelink.TrackEndReason`.

        The ``original`` attribute was removed. Use ``Track.extras`` to attach additional data to a track instead.

    Attributes
    ----------
    node: :class:`~wavelink.Node`
        The node that the event pertains to.
    player: :class:`~wavelink.Player` | None
        The player associated with this event. Could be ``None``.
    guild: :class:`discord.Guild` | None
        The guild associated with this event. Could be ``None``.
    track: :class:`~wavelink.Track`
        The track received from Lavalink regarding this event.
    reason: :class:`~wavelink.TrackEndReason`
        The reason Lavalink ended this track.
    """

    _event_name = "track_end"
    __slots__ = ("reason",)

    def __init__(self, node: Node, *, data: TrackEndEventT) -> None:
        super().__init__(node, data=data)
        reason: TrackEndReasonT = data["reason"]
        self.reason: TrackEndReason = TrackEndReason(reason)


class TrackStuckPayload(_BaseTrackPayload):
    """Payload received in the :func:`on_wavelink_track_stuck` event.

    .. versionchanged:: 4.0.0

        This class was renamed from ``TrackStuckEventPayload``.

        Added the ``node`` and ``guild`` attributes.

    Attributes
    ----------
    node: :class:`~wavelink.Node`
        The node that the event pertains to.
    player: :class:`~wavelink.Player` | None
        The player associated with this event. Could be ``None``.
    guild: :class:`discord.Guild` | None
        The guild associated with this event. Could be ``None``.
    track: :class:`~wavelink.Track`
        The track received from Lavalink regarding this event.
    threshold: int
        The Lavalink threshold associated with this event.
    """

    _event_name = "track_stuck"
    __slots__ = ("threshold",)

    def __init__(self, node: Node, *, data: TrackStuckEventT) -> None:
        super().__init__(node, data=data)
        self.threshold: int = data["thresholdMs"]


class TrackExceptionPayload(_BaseTrackPayload):
    """Payload received in the :func:`on_wavelink_track_exception` event.

    .. versionchanged:: 4.0.0

        This class was renamed from ``TrackExceptionEventPayload``.

        Added the ``node`` and ``guild`` attributes.

        The ``exception`` attribute is now a :class:`~wavelink.TrackException`.

    Attributes
    ----------
    node: :class:`~wavelink.Node`
        The node that the event pertains to.
    player: :class:`~wavelink.Player` | None
        The player associated with this event. Could be ``None``.
    guild: :class:`discord.Guild` | None
        The guild associated with this event. Could be ``None``.
    track: :class:`~wavelink.Track`
        The track received from Lavalink regarding this event.
    exception: :class:`~wavelink.TrackException`
        The exception data received via Lavalink.
    """

    _event_name = "track_exception"
    __slots__ = ("exception",)

    def __init__(self, node: Node, *, data: TrackExceptionEventT) -> None:
        super().__init__(node, data=data)
        self.exception = TrackException(data=data["exception"])


class WebsocketClosedPayload(_BasePayload):
    """Payload received in the :func:`on_wavelink_websocket_closed` event.

    .. versionchanged:: 4.0.0

        This class was renamed from ``WebsocketClosedEventPayload``.

        Added the ``node`` and ``guild`` attributes.

        The ``by_remote`` attribute was renamed to ``by_discord`` and ``code`` is now an :class:`int`.

    Attributes
    ----------
    node: :class:`~wavelink.Node`
        The node that the event pertains to.
    player: :class:`~wavelink.Player` | None
        The player associated with this event. Could be ``None``.
    guild: :class:`discord.Guild` | None
        The guild associated with this event. Could be ``None``.
    code: int
        The close code received from Discord.
    reason: str
        The reason the websocket was closed.
    by_discord: bool
        ``True`` if discord closed the websocket. ``False`` otherwise.
    """

    _event_name = "websocket_closed"
    __slots__ = ("by_discord", "code", "guild", "node", "player", "reason")

    def __init__(self, node: Node, *, data: WebSocketClosedEventT) -> None:
        super().__init__()

        self.node = node
        self.reason: str = data["reason"]
        self.code: int = data["code"]
        self.player = node.get_player(int(data["guildId"]))
        self.guild: Guild | None = self.player._guild if self.player else None
        self.by_discord: bool = data["byRemote"]


class PlayerUpdatePayload(_BasePayload):
    """Payload received in the :func:`on_wavelink_player_update` event.

    .. versionchanged:: 4.0.0

        This class was renamed from ``PlayerUpdateEventPayload``.

        Added the ``node``, ``guild`` and ``raw_state`` attributes.

    Attributes
    ----------
    node: :class:`~wavelink.Node`
        The node that the event pertains to.
    player: :class:`~wavelink.Player` | None
        The player associated with this event. Could be ``None``.
    guild: :class:`discord.Guild` | None
        The guild associated with this event. Could be ``None``.
    time: int
        Unix timestamp in milliseconds, when this event fired.
    position: int
        The position of the currently playing track in milliseconds.
    connected: bool
        Whether Lavalink is connected to the voice gateway.
    ping: int
        The ping of the node to the Discord voice server in milliseconds (-1 if not connected).
    raw_state: dict[str, Any]
        The raw player state received from Lavalink as a :class:`dict`.
    """

    _event_name = "player_update"
    __slots__ = ("connected", "guild", "node", "ping", "player", "position", "raw_state", "time")

    def __init__(self, node: Node, *, data: PlayerUpdateMsgT) -> None:
        super().__init__()
        self.node = node
        self.player = node.get_player(int(data["guildId"]))
        self.guild: Guild | None = self.player._guild if self.player else None

        state = data["state"]
        self.connected: bool = state["connected"]
        self.position: int = state["position"]
        self.ping: int = state["ping"]
        self.time: int = state["time"]
        self.raw_state = state


class NodeStatsPayload(_BasePayload):
    """Payload received in the :func:`on_wavelink_node_stats` event.

    .. versionchanged:: 4.0.0

        This class was renamed from ``StatsEventPayload``.

        Added the ``node`` attribute. The stats are now available via the ``stats`` attribute.

    Attributes
    ----------
    node: :class:`~wavelink.Node`
        The node that the event pertains to.
    stats: :class:`~wavelink.StatsData`
        See Also: :class:`~wavelink.StatsData`
    """

    _event_name = "node_stats"
    __slots__ = ("node", "stats")

    def __init__(self, node: Node, *, data: StatsData) -> None:
        super().__init__()
        self.node = node
        self.stats = data


class NodeReadyPayload(_BasePayload):
    """Payload received in the :func:`on_wavelink_node_ready` event.

    .. versionchanged:: 4.0.0

        This class was renamed from ``NodeReadyEventPayload``.

    Attributes
    ----------
    node: :class:`~wavelink.Node`
        The node that has connected or reconnected.
    resumed: bool
        Whether this node was successfully resumed.
    session_id: str
        The session ID associated with this node.
    """

    _event_name = "node_ready"
    __slots__ = ("node", "resumed", "session_id")

    def __init__(self, node: Node, *, data: ReadyMsgT) -> None:
        self.node = node
        self.resumed: bool = data["resumed"]
        self.session_id: str = data["sessionId"]
