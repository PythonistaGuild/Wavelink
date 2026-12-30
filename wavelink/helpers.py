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
from typing import TYPE_CHECKING, Any, Protocol

from ._lib import commands
from .enums import EventType
from .exceptions import LavalinkError, TrackException


if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from .node import Node, Pool
    from .player import Player
    from .tracks import Track


__all__ = (
    "Context",
    "DefaultInactivityStrategy",
    "DefaultRecommendationStrategy",
    "InactivityStrategy",
    "LoadBalancingStrategy",
    "NodeStrategy",
    "RecommendationStrategy",
)


class Context(commands.Context[Any]):
    wave: Pool


class NodeStrategy(Protocol):
    def select(self, nodes: Mapping[str, Node]) -> Node | None: ...


class LoadBalancingStrategy(NodeStrategy):
    def select(self, nodes: Mapping[str, Node]) -> Node | None:
        return min((n for n in nodes.values() if not n.is_disqualified()), key=lambda n: n.penalty(), default=None)


class InactivityStrategy(Protocol):
    async def check(self, player: Player, event: EventType) -> bool: ...

    async def action(self, player: Player, event: EventType) -> None: ...


class DefaultInactivityStrategy(InactivityStrategy):
    def __init__(self) -> None:
        self._tasks: set[asyncio.Task[None]] = set()

    async def _grace(self, player: Player, event: EventType) -> None:
        await asyncio.sleep(5)

        if await self.check(player, event):
            await player.destroy()

    async def check(self, player: Player, event: EventType) -> bool:
        if player.is_paused:
            return False

        if player.ping == -1:
            return False

        members = [m for m in player.channel.members if not m.bot]
        if members:
            return False

        return event in (EventType.TrackEnd, EventType.TrackException, EventType.TrackStuck)

    async def action(self, player: Player, event: EventType) -> None:
        task = asyncio.create_task(self._grace(player, event))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)


class RecommendationStrategy(Protocol):
    """Protocol used by :class:`~wavelink.Player` to find recommended tracks when :attr:`~wavelink.Player.autoplay` is set to
    ``AutoPlay.with_recommendations``.

    Implement this protocol to customize how recommended tracks are found. See:
    :attr:`~wavelink.Player.recommendation_strategy`.
    """

    async def recommend(self, player: Player, seeds: list[Track]) -> Iterable[Track]:
        """|coro|

        Method called by the :class:`~wavelink.Player` when more recommended tracks are needed.

        .. note::

            Tracks which were recently played or are already in a queue on the player are not added to
            :attr:`~wavelink.Player.auto_queue`.

        Parameters
        ----------
        player: :class:`~wavelink.Player`
            The player to find recommended tracks for.
        seeds: list[:class:`~wavelink.Track`]
            The tracks recently played by the player, starting with the most recent. Could be empty.

        Returns
        -------
        Iterable[Track]
            The recommended tracks. A :class:`~wavelink.Search` can be returned directly.
        """
        ...


class DefaultRecommendationStrategy(RecommendationStrategy):
    """The default :class:`~wavelink.RecommendationStrategy` used by :class:`~wavelink.Player`.

    Recommended tracks are found with the most recently played track from one of the following sources:

    - ``youtube``: A YouTube mix based on the track.
    - ``spotify``: Recommendations from Spotify based on the track. Requires the ``LavaSrc`` plugin.
    - ``deezer``: Recommendations from Deezer based on the track. Requires the ``LavaSrc`` plugin.

    Tracks from any other source are not used. If Lavalink is unable to load the recommendations, no tracks are returned.
    """

    async def recommend(self, player: Player, seeds: list[Track]) -> Iterable[Track]:
        for seed in seeds:
            match seed.source:
                case "youtube":
                    query = f"https://www.youtube.com/watch?v={seed.identifier}&list=RD{seed.identifier}"
                case "spotify":
                    query = f"sprec:mix:track:{seed.identifier}"
                case "deezer":
                    query = f"dzrec:{seed.identifier}"
                case _:
                    continue

            try:
                return await player.node.load_tracks(query)
            except (TrackException, LavalinkError):
                break

        return []
