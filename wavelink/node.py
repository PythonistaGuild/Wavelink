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

import asyncio
import logging
import re
import secrets
from functools import cached_property
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, ClassVar, Unpack
from urllib.parse import urlparse

import aiohttp
from async_utils import task_cache

import wavelink

from ._lib import commands
from .backoff import Backoff
from .data import *
from .enums import AutoPlay, EventType, Source
from .events import *
from .exceptions import *
from .helpers import LoadBalancingStrategy
from .player import Player
from .tracks import Search, Track
from .utils import JSON_DUMPS, JSON_LOADS, MISSING, NodeMapping
from .websocket import Websocket


if TYPE_CHECKING:
    from collections.abc import Mapping, MutableMapping

    from aiohttp.client import _RequestContextManager

    from ._lib import Client, Connectable
    from .helpers import InactivityStrategy, NodeStrategy
    from .types_.node import NodeOptionsT
    from .types_.rest import (
        HTTPMethod,
        InfoRespT,
        LoadResultDataT,
        PlayerRespT,
        RoutePlannerRespT,
        TrackRespT,
        UpdatePlayerReqT,
        UpdateSessionReqT,
        UpdateSessionRespT,
    )
    from .types_.websocket import StatsDataT


__all__ = ("MusicBot", "Node", "Pool")


LOGGER: logging.Logger = logging.getLogger(__name__)


class _EmptyResult(Exception): ...


class Route:
    def __init__(
        self,
        uri: str,
        path: str,
        /,
        *,
        method: HTTPMethod | None = None,
        extra_headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        data: Mapping[Any, Any] | list[Any] | None = None,
    ) -> None:
        self._uri = uri.lower().removesuffix("/")
        self._path = path.removesuffix("/").removeprefix("/")
        self._method: HTTPMethod = method or "GET"
        self._extra_headers = extra_headers or {}
        self._params = params or {}
        self._data = data
        self._url = f"{self._uri}/{self._path.removeprefix('/')}"

    def request(self, client: aiohttp.ClientSession, *, headers: MutableMapping[str, str]) -> _RequestContextManager:
        headers = {**headers, **self._extra_headers}

        data = aiohttp.BytesPayload(JSON_DUMPS(self._data), content_type="application/json") if self._data else None
        req = client.request(self._method, url=self._url, headers=headers, params=self._params, data=data)
        return req

    @property
    def url(self) -> str:
        return self._url

    @property
    def path(self) -> str:
        return self._path

    @property
    def method(self) -> HTTPMethod:
        return self._method

    @property
    def extra_headers(self) -> MappingProxyType[str, str]:
        return MappingProxyType(self._extra_headers)

    @extra_headers.setter
    def extra_headers(self, value: Mapping[str, str], /) -> None:
        self._extra_headers = value


class Node:
    MAX_RESUME: ClassVar[int] = 120

    def __init__(
        self,
        uri: str,
        *,
        password: str,
        client_id: int,
        client: Client | commands.Bot = MISSING,
        identifier: str = MISSING,
        http_session: aiohttp.ClientSession | None = None,
        reconnect: bool = True,
        max_reconnects: int | None = None,
        resume: bool = True,
        resume_timeout: int = 60,
        heartbeat: float = 15,
        request_timeout: float | None = 30,
        inactivity_strategy: InactivityStrategy | type[InactivityStrategy] | None = None,
    ) -> None:
        self._players: MutableMapping[int, Player] = {}
        self._uri = uri
        self._password = password
        self._identifier = identifier if identifier is not MISSING else secrets.token_hex(8)
        self._client_id = client_id
        self._client = client
        self._is_connected = False
        self._http = http_session
        self._owns_http = http_session is None
        self._socket: Websocket | None = None

        self._stats: StatsData = MISSING
        self._raw_stats: StatsDataT = {}
        self._penalty_compound: int = 0

        self._should_reconnect = reconnect
        self._max_reconnects: int | None = max(0, max_reconnects) if max_reconnects is not None else None
        self._ua = f"Wavelink/{wavelink.__version__} ({client_id})"
        self._session_id: str | None = None
        self._should_resume = resume
        self._resume_timeout = min(max(1, resume_timeout), self.MAX_RESUME)
        self._heartbeat = max(5, heartbeat)
        self._request_timeout = request_timeout
        self._is_closing: bool = False
        self._is_reconnecting: bool = False
        self._reconnect_task: asyncio.Task[Any] | None = None

        self._session_event: asyncio.Event = asyncio.Event()
        self._tasks: set[asyncio.Task[None]] = set()
        self._inactivity = inactivity_strategy

    def __call__(self, client: Client, channel: Connectable) -> Player:
        return Player(client, channel, node=self)

    def __repr__(self) -> str:
        return f"Node(identifier={self._identifier!r}, session_id={self._session_id!r}, players={len(self._players)})"

    def __hash__(self) -> int:
        return hash(self._identifier)

    def _is_url(self, value: str, /) -> bool:
        try:
            result = urlparse(value)
            return all((result.scheme, result.netloc))
        except Exception:
            return False

    def is_connected(self) -> bool:
        return self._is_connected

    def has_stats(self) -> bool:
        return self._stats is not MISSING

    @property
    def identifier(self) -> str:
        return self._identifier

    @property
    def inactivity_strategy(self) -> InactivityStrategy | type[InactivityStrategy] | None:
        return self._inactivity

    @cached_property
    def headers(self) -> MutableMapping[str, str]:
        return {"Authorization": self._password}

    def ws_headers(self, session_id: str | None = None) -> MappingProxyType[str, str]:
        headers = {"Authorization": self._password, "User-Id": str(self._client_id), "Client-Name": self._ua}
        if session_id:
            headers["Session-Id"] = session_id

        return MappingProxyType(headers)

    async def _setup(self) -> None:
        if not self._http or self._http.closed:
            timeout = aiohttp.ClientTimeout(total=self._request_timeout)
            self._http = aiohttp.ClientSession(timeout=timeout)
            self._owns_http = True

        version = await self.fetch_version()
        match = re.match(r"4\.(\d+)", version)

        if not match or int(match[1]) < 2:
            LOGGER.warning(
                "Potentially unsupported version of Lavalink found. Wavelink supports Lavalink 4 (>= 4.2.0). Found: %s",
                version,
            )

        await self.setup_hook()

    async def setup_hook(self) -> None: ...

    async def connect(self, headers: Mapping[str, str] | None = None, *, soft: bool = False) -> ...:
        if self._is_connected:
            raise NodeError(f"{self!r} is already connected.")

        if not soft:
            await self._setup()

        ws = Websocket(self)
        await ws.connect(headers or self.ws_headers())
        self._socket = ws
        self._is_connected = True

        try:
            async with asyncio.timeout(5):
                await self._session_event.wait()
                self._session_event.clear()

                if self._should_resume:
                    await self.update_session(data={"resuming": self._should_resume, "timeout": self._resume_timeout})
        except Exception:
            if soft:
                await ws.close()
                self._is_connected = False
            else:
                await self.close()

            raise

    async def _reconnect(self, *, resume: bool = False) -> None:
        if self._is_reconnecting:
            return

        if not self._should_reconnect:
            LOGGER.warning("Reconnecting for %r has been disabled. Disconnecting.", self)
            if self._socket:
                await self._socket.close()

            return

        self._is_reconnecting = True
        self._reconnect_task = asyncio.current_task()
        LOGGER.warning("Attempting reconnect logic on %r.", self)

        backoff = Backoff(maximum_time=10, maximum_tries=None)
        headers = self.ws_headers(session_id=self._session_id if (self._should_resume and resume) else None)

        if self._socket:
            await self._socket.close()
            self._socket = None

        self._is_connected = False

        tries = self._max_reconnects
        while tries is None or tries != 0:
            try:
                await self.connect(headers, soft=True)
            except Exception as e:
                # TODO: Check for Auth errors etc...
                LOGGER.debug("Failed to connect on %r: %s", self, e)
            else:
                break

            if tries is not None:
                tries -= 1

            delay = backoff.calculate()
            LOGGER.warning("Reconnection on %r failed... Attempting again in %d seconds.", self, delay)
            await asyncio.sleep(delay)

        self._is_reconnecting = False
        self._reconnect_task = None

        if not self._is_connected:
            await self._cleanup_stale()
            raise NodeDisconnectedError(f"{self!r} was unable to reconnect. No attempts remaining.")

    async def close(self) -> None:
        if self._is_closing:
            return

        self._is_closing = True

        if self._reconnect_task:
            self._reconnect_task.cancel()
            self._is_reconnecting = False

        if self._should_resume and self._is_connected:
            try:
                async with asyncio.timeout(3):
                    await self.update_session(data={"resuming": False, "timeout": self._resume_timeout})
            except Exception as e:
                LOGGER.debug("Unable to disable resuming on %s: %s", self, e)

        if self._http and self._owns_http:
            try:
                await self._http.close()
            except Exception as e:
                LOGGER.debug("Unable to gracefully close 'aiohttp.ClientSession' on %s: %s", self, e)

        if self._socket:
            try:
                await self._socket.close()
            except Exception as e:
                LOGGER.debug("Unable to gracefully close 'Websocket' on %s: %s", self, e)

        await self._cleanup_stale()

        self._stats = MISSING
        self._raw_stats = {}
        self._session_id = None
        self._is_connected = False
        self._is_closing = False

    async def _cleanup_stale(self) -> ...:
        players = list(self._players.values())
        for player in players:
            try:
                await player.destroy()
            except Exception:
                # TODO: Logging...
                pass

    def _update_stats(self, stats: StatsDataT, *, update: bool = True) -> StatsData:
        # General
        players = stats.get("players", 0)
        playing = stats.get("playingPlayers", 0)
        uptime = stats.get("uptime", 0)
        frames = stats.get("frameStats", None)

        # CPU
        cpu = stats.pop("cpu")
        cores = cpu.get("cores")
        system = cpu.get("systemLoad")
        lavalink = cpu.get("lavalinkLoad")

        # Memory
        mem = stats.pop("memory")

        # Dataclasses
        cpu_stats = CPUData(cores=cores, system=system, lavalink=lavalink)
        mem_stats = MemoryData(**mem)
        frame_stats = FrameData(**frames) if frames else None

        data = StatsData(
            players=players,
            playing=playing,
            uptime=uptime,
            memory=mem_stats,
            cpu=cpu_stats,
            frames=frame_stats,
        )

        if update:
            self._raw_stats = stats
            self._stats = data

        return data

    def cpu_penalty(self) -> float:
        # impacts the overall penalty score the highest...
        # Audio processing is a CPU intensive task; adding a player to an already highly loaded CPU is going to impact
        # experience much greater than adding a player to a node
        # ...experiencing some network stutter with lower CPU usage for example.
        # lavalink cpu usage is considered much more impactful than overall CPU usage
        if self._stats is MISSING:
            return float("inf")

        system = self._stats.cpu.system**2 * 10
        lavalink = self._stats.cpu.lavalink**2 * 125
        penalty = system + lavalink

        return penalty

    def memory_penalty(self) -> float:
        # impacts overall penalty lightly-moderately using a gentle superlinear curve...
        if self._stats is MISSING:
            return float("inf")

        ratio = self._stats.memory.free / self._stats.memory.allocated
        penalty = (1 - ratio) ** 1.5 * 5

        return penalty

    def frame_penalty(self) -> float:
        # impacts overall penalty lightly-highly based on deficit and nulled frames...
        # nulled frames are usually considered less impactful as they *usually* correlate to transient issues
        # ... (e.g network issues, small cpu buffering, YouTube issues, etc...)
        # deficit frames are weighted stronger as they can indicate longer term issues with the node
        # ...being able to keep up.
        if self._stats is MISSING:
            return float("inf")

        if not self._stats.frames:
            return 0

        nulled = (self._stats.frames.nulled / 3000) * 300
        deficit = (abs(self._stats.frames.deficit) / 3000) * 600
        penalty = nulled + deficit

        return penalty

    def player_penalty(self) -> float:
        if self._stats is MISSING:
            return float("inf")
        # impacts the overall penalty lightly
        # Resource stats are much more important than overall player counts (playing or not)
        # This penalty score is mostly going to impact decisions on nodes that have close scores to prevent
        # any one healthy node consuming more players than it should...
        return self._stats.playing * 0.1

    def penalty(self) -> float:
        if self._stats is MISSING:
            return float("inf")

        return self.cpu_penalty() + self.memory_penalty() + self.frame_penalty() + self.player_penalty()

    @property
    def penalty_compound(self) -> int:
        return self._penalty_compound

    @penalty_compound.setter
    def penalty_compound(self, value: int, /) -> None:
        # Min 0
        self._penalty_compound = max(0, value)

    def composite_penalty(self) -> float:
        return self.penalty() + self._penalty_compound

    def is_disqualified(self) -> bool:
        return not self._is_connected or self._is_reconnecting

    async def request(self, route: Route) -> bytes | None:
        if not self._http or self._http.closed:
            raise NodeDisconnectedError(f"{self!r} is not currently connected. Please connect the Node first.")

        data: bytes | None = None

        async with route.request(self._http, headers=self.headers) as resp:
            status = resp.status

            if status == 204:
                return
            elif status >= 500:
                raise HTTPException(status=status)

            try:
                data = await resp.read()
            except Exception as e:
                raise WavelinkException(f"{self!r} error processing data in request {route.url!r}: {e}")

            if status >= 300:
                if data:
                    raise LavalinkError(data=JSON_LOADS(data))

                else:
                    raise HTTPException(status=status)

        return data

    async def request_json(self, route: Route) -> Any:
        bites = await self.request(route)

        if not bites:
            return {}

        return JSON_LOADS(bites)

    # GET /loadtracks
    async def raw_load_tracks(self, identifier: str, /) -> LoadResultDataT:
        if not identifier:
            raise ValueError("The 'identifier' parameter cannot be empty.")

        route = Route(self._uri, "/v4/loadtracks", params={"identifier": identifier})
        data: LoadResultDataT = await self.request_json(route=route)
        return data

    @task_cache.lrutaskcache(ttl=60 * 60, maxsize=256, evict_on_exception=True)
    async def _load_tracks(self, identifier: str, /) -> LoadResultDataT:
        data: LoadResultDataT = await self.raw_load_tracks(identifier)

        if data["loadType"] == "empty":
            raise _EmptyResult

        if data["loadType"] == "error":
            inner = data["data"]
            cause = inner["cause"]
            raise TrackException(f"Unable to load tracks with search: {identifier!r}: {cause}", data=inner)

        return data

    async def load_tracks(self, identifier: str, /) -> Search:
        data: LoadResultDataT

        try:
            data = await asyncio.shield(self._load_tracks(identifier))
        except _EmptyResult:
            data = {"loadType": "empty", "data": {}}

        return Search(identifier, data=data)

    async def search(self, search: str, /, *, source: Source | str = Source.youtube_music) -> Search:
        if self._is_url(search) or source is Source.local:
            return await self.load_tracks(search)

        identifier = f"{source.removesuffix(':')}:{search}"
        return await self.load_tracks(identifier)

    # GET /decodetrack
    async def raw_decode_track(self, encoded: str, /) -> TrackRespT:
        if not encoded:
            raise ValueError("The 'encoded' parameter cannot be empty.")

        route = Route(self._uri, "/v4/decodetrack", method="GET", params={"encodedTrack": encoded})
        return await self.request_json(route)

    async def decode_track(self, encoded: str, /) -> Track:
        return Track(await self.raw_decode_track(encoded))

    # POST /decodetracks
    async def raw_decode_tracks(self, encoded: list[str], /) -> list[TrackRespT]:
        if not encoded:
            raise ValueError("The 'encoded' parameter cannot be empty.")

        route = Route(self._uri, "/v4/decodetracks", method="POST", data=encoded)
        return await self.request_json(route)

    async def decode_tracks(self, encoded: list[str], /) -> list[Track]:
        return [Track(track) for track in await self.raw_decode_tracks(encoded)]

    # GET /sessions/{sessionId}/players/{guildId}
    async def raw_fetch_player(self, guild_id: str | int, /) -> PlayerRespT:
        route = Route(self._uri, f"/v4/sessions/{self._session_id}/players/{guild_id}")
        return await self.request_json(route)

    # GET /sessions/{sessionId}/players
    async def raw_fetch_players(self) -> list[PlayerRespT]:
        route = Route(self._uri, f"/v4/sessions/{self._session_id}/players")
        return await self.request_json(route)

    # PATCH /sessions/{sessionId}/players/{guildId}
    async def update_player(self, guild_id: str | int, /, *, data: UpdatePlayerReqT, no_replace: bool = True) -> PlayerRespT:
        path = f"/v4/sessions/{self._session_id}/players/{guild_id}"
        route = Route(self._uri, path, method="PATCH", params={"noReplace": str(no_replace).lower()}, data=data)

        result: PlayerRespT = await self.request_json(route)
        if player := self.get_player(int(guild_id)):
            player._player_update(result)

        return result

    # DELETE /sessions/{sessionId}/players/{guildId}
    async def destroy_player(self, guild_id: str | int, /) -> None:
        route = Route(self._uri, f"/v4/sessions/{self._session_id}/players/{guild_id}", method="DELETE")
        await self.request(route)

    # PATCH /sessions/{sessionId}
    async def update_session(self, data: UpdateSessionReqT) -> UpdateSessionRespT:
        route = Route(self._uri, f"/v4/sessions/{self._session_id}", method="PATCH", data=data)

        result = await self.request_json(route)
        return result

    # GET /info
    async def raw_fetch_info(self) -> InfoRespT:
        route = Route(self._uri, "/v4/info", method="GET")
        return await self.request_json(route)

    # GET /version (no /v4/)
    async def fetch_version(self) -> str:
        route = Route(self._uri, "/version", method="GET")
        return (await self.request(route) or b"").decode("UTF-8")

    # GET /stats
    async def raw_fetch_stats(self) -> StatsDataT:
        route = Route(self._uri, "/v4/stats", method="GET")
        return await self.request_json(route)

    async def fetch_stats(self, *, update: bool = False) -> StatsData:
        raw = await self.raw_fetch_stats()
        return self._update_stats(raw, update=update)

    # GET /routeplanner/status
    async def raw_fetch_route_planner_status(self) -> RoutePlannerRespT | None:
        route = Route(self._uri, "/v4/routeplanner/status", method="GET")
        return await self.request_json(route) or None

    async def fetch_route_planner_status(self) -> RoutePlannerData | None:
        raw = await self.raw_fetch_route_planner_status()
        if not raw:
            return

        details = raw["details"]
        current = details.get("currentAddress")

        failing = [
            FailingAddressData(
                address=data["failingAddress"].removeprefix("/"),
                timestamp=data["failingTimestamp"],
                time=data["failingTime"],
            )
            for data in details["failingAddresses"]
        ]

        return RoutePlannerData(
            type=raw["class"],
            ip_block=IPBlockData(**details["ipBlock"]),
            failing_addresses=failing,
            rotate_index=details.get("rotateIndex"),
            ip_index=details.get("ipIndex"),
            current_address=current.removeprefix("/") if current else None,
            current_address_index=details.get("currentAddressIndex"),
            block_index=details.get("blockIndex"),
        )

    # POST /routeplanner/free/address
    async def free_address(self, address: str, /) -> None:
        route = Route(self._uri, "/v4/routeplanner/free/address", method="POST", data={"address": address})
        await self.request(route)

    # POST /routeplanner/free/all
    async def free_all_addresses(self) -> None:
        route = Route(self._uri, "/v4/routeplanner/free/all", method="POST")
        await self.request(route)

    def _event_factory(self, name: str, data: Any) -> type | None:
        cls = _BasePayload._registry.get(name)
        if not cls:
            return

        return cls(self, data=data)

    def _player_dispatch(self, event: str, payload: Any) -> None:
        player = getattr(payload, "player", None)
        if not player:
            return

        if player._autoplay is not AutoPlay.disabled:
            player._autoplay_dispatched(event, payload)

        if player._inactivity is None:
            return

        task = asyncio.create_task(player._event_dispatched(EventType(event)), name=f"Wavelink:PlayerEvent-{event}")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def _dispatch(self, name: str, data: Any) -> None:
        # Event data payload...
        payload = self._event_factory(name, data)

        # Dispatch to Client/Bot if Node has one...
        if self._client is not MISSING:
            event = f"wavelink_{name}"
            self._client.dispatch(event, payload) if payload else self._client.dispatch(event)

        # Dispatch to Player for Inactivity checks etc...
        self._player_dispatch(name, payload)

        # Check if we can dispatch to Node built-in events...
        func = getattr(self, f"on_{name}", None)
        if not func or getattr(func, "__func__", None) in self._default_hooks:
            return

        coro = func(payload) if payload else func()
        t = asyncio.create_task(coro, name=f"Wavelink:NodeEvent-{name}")

        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)

    def get_player(self, guild_id: int, /) -> Player | None:
        return self._players.get(guild_id)

    async def on_track_start(self, payload: TrackStartPayload) -> None: ...

    async def on_track_end(self, payload: TrackEndPayload) -> None: ...

    async def on_track_stuck(self, payload: TrackStuckPayload) -> None: ...

    async def on_track_exception(self, payload: TrackExceptionPayload) -> None: ...

    async def on_websocket_closed(self, payload: WebsocketClosedPayload) -> None: ...

    _default_hooks: ClassVar[frozenset[Any]] = frozenset(
        (
            on_track_start,
            on_track_end,
            on_track_stuck,
            on_track_exception,
            on_websocket_closed,
        )
    )


# TODO: Correct arg typings...
class Pool:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._nodes: NodeMapping = NodeMapping(kwargs.pop("default_strategy", LoadBalancingStrategy))
        self._is_closing: bool = False
        self._inactivity: InactivityStrategy | type[InactivityStrategy] | None = kwargs.pop("inactivity_strategy", None)

    def __call__(self, client: Client, channel: Connectable) -> Player:
        # NOTE: Allows passing Pool to Channel.connect(cls=...)

        node = self.get_node()
        return Player(client, channel, node=node)

    @property
    def inactivity_strategy(self) -> InactivityStrategy | type[InactivityStrategy] | None:
        return self._inactivity

    @property
    def default_strategy(self) -> NodeStrategy:
        return self._nodes._default_strategy

    def _check_identifier(self, node: Node) -> None:
        existing = self._nodes.get(node.identifier)

        if existing and existing is not node and (existing._is_connected or existing._is_reconnecting):
            raise NodeError(f"A Node with the identifier {node.identifier!r} is already in use.")

    def add_node(self, node: Node) -> None:
        if self._is_closing:
            raise PoolClosedError(f"Unable to add {node!r}. The Pool is closing or has already been closed.")

        if not node.is_connected():
            raise NodeDisconnectedError(f"{node!r} is not currently connected. Please connect the Node before adding.")

        self._check_identifier(node)
        self._nodes[node.identifier] = node

    async def create_node(self, uri: str, *, password: str, client_id: int, **options: Unpack[NodeOptionsT]) -> Node:
        """|coro|

        Method which creates and connects a :class:`~wavelink.Node`, and adds it to the pool.

        Accepts the same parameters as :class:`~wavelink.Node`. If ``inactivity_strategy`` is not passed, the strategy set on
        the pool is used.

        .. versionadded:: 4.0.0

        Raises
        ------
        PoolClosedError
            The pool is closing or has already been closed.
        NodeError
            A node with the same identifier is already in use in the pool.

        Returns
        -------
        Node
            The connected node.
        """
        if self._is_closing:
            raise PoolClosedError("Unable to create a Node. The Pool is closing or has already been closed.")

        options.setdefault("inactivity_strategy", self._inactivity)
        node = Node(uri, password=password, client_id=client_id, **options)

        self._check_identifier(node)

        try:
            await node.connect()
            self.add_node(node)
        except BaseException:
            await node.close()
            raise

        return node

    def get_node(
        self,
        identifier: str | None = None,
        /,
        *,
        strategy: NodeStrategy | type[NodeStrategy] = MISSING,
    ) -> Node | None:
        if identifier:
            return self._nodes.get(identifier)

        return self._nodes.select(strategy)

    async def shutdown(self) -> None:
        if self._is_closing:
            return

        self._is_closing = True

        for node in self._nodes.values():
            await node.close()

    async def search(
        self,
        search: str,
        /,
        *,
        source: Source | str = Source.youtube_music,
        node: Node | None = None,
    ) -> Search:
        node = node or self.get_node()
        if not node:
            raise NodeNotFound("No Node was provided or could be found to search with.")

        return await node.search(search, source=source)


class MusicBot(commands.Bot, Pool):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        Pool.__init__(self, *args, **kwargs)

    async def close(self) -> None:
        await self.shutdown()
        await super().close()
