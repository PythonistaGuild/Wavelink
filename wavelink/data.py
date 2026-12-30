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

from dataclasses import dataclass


__all__ = ("CPUData", "FailingAddressData", "FrameData", "IPBlockData", "MemoryData", "RoutePlannerData", "StatsData")


@dataclass(slots=True, frozen=True)
class MemoryData:
    """Represents Memory Stats.

    Attributes
    ----------
    free: int
        The amount of free memory in bytes.
    used: int
        The amount of used memory in bytes.
    allocated: int
        The amount of allocated memory in bytes.
    reservable: int
        The amount of reservable memory in bytes.
    """

    free: int
    used: int
    allocated: int
    reservable: int


@dataclass(slots=True, frozen=True)
class CPUData:
    """Represents CPU Stats.

    Attributes
    ----------
    cores: int
        The number of CPU cores available on the node.
    system: float
        The system load of the node.
    lavalink: float
        The load of Lavalink on the node.
    """

    cores: int
    system: float
    lavalink: float


@dataclass(slots=True, frozen=True)
class FrameData:
    """Represents Frame Stats.

    Attributes
    ----------
    sent: int
        The amount of frames sent to Discord.
    nulled: int
        The amount of frames that were nulled.
    deficit: int
        The difference between sent frames and the expected amount of frames.
    """

    sent: int
    nulled: int
    deficit: int


@dataclass(slots=True, frozen=True)
class StatsData:
    """Represents the Stats information received via :meth:`~wavelink.Node.fetch_stats` or the
    :func:`on_wavelink_node_stats` event.

    Attributes
    ----------
    players: int
        The amount of players connected to the node (Lavalink).
    playing: int
        The amount of players playing a track.
    uptime: int
        The uptime of the node in milliseconds.
    memory: :class:`~wavelink.MemoryData`
        See Also: :class:`~wavelink.MemoryData`
    cpu: :class:`~wavelink.CPUData`
        See Also: :class:`~wavelink.CPUData`
    frames: :class:`~wavelink.FrameData` | None
        See Also: :class:`~wavelink.FrameData`. This could be ``None``.
    """

    players: int
    playing: int
    uptime: int
    memory: MemoryData
    cpu: CPUData
    frames: FrameData | None


@dataclass(slots=True, frozen=True)
class IPBlockData:
    """Represents the IP Block used by the route planner.

    Attributes
    ----------
    type: str
        The type of the IP block. Either ``Inet4Address`` or ``Inet6Address``.
    size: str
        The size of the IP block.
    """

    type: str
    size: str


@dataclass(slots=True, frozen=True)
class FailingAddressData:
    """Represents an address marked as failing by the route planner.

    Attributes
    ----------
    address: str
        The failing address. Can be passed to :meth:`~wavelink.Node.free_address`.
    timestamp: int
        Unix timestamp in milliseconds, when the address failed.
    time: str
        The time the address failed, as a readable string received from Lavalink.
    """

    address: str
    timestamp: int
    time: str


@dataclass(slots=True, frozen=True)
class RoutePlannerData:
    """Represents the Route Planner information received via :meth:`~wavelink.Node.fetch_route_planner_status`

    Attributes
    ----------
    type: str
        The name of the route planner being used by the node.
    ip_block: :class:`~wavelink.IPBlockData`
        See Also: :class:`~wavelink.IPBlockData`
    failing_addresses: list[:class:`~wavelink.FailingAddressData`]
        The addresses currently marked as failing. See Also: :class:`~wavelink.FailingAddressData`
    rotate_index: str | None
        The number of rotations. Could be ``None`` if the type is not ``RotatingIpRoutePlanner``.
    ip_index: str | None
        The current offset in the IP block. Could be ``None`` if the type is not ``RotatingIpRoutePlanner``.
    current_address: str | None
        The current address being used. Could be ``None`` if the type is not ``RotatingIpRoutePlanner``.
    current_address_index: str | None
        The current offset in the IP block. Could be ``None`` if the type is not ``NanoIpRoutePlanner`` or
        ``RotatingNanoIpRoutePlanner``.
    block_index: str | None
        The index of the /64 block addresses are chosen from. This number increases on each ban. Could be ``None`` if the
        type is not ``RotatingNanoIpRoutePlanner``.
    """

    type: str
    ip_block: IPBlockData
    failing_addresses: list[FailingAddressData]
    rotate_index: str | None
    ip_index: str | None
    current_address: str | None
    current_address_index: str | None
    block_index: str | None
