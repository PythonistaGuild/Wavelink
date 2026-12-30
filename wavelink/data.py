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
    free: int
    used: int
    allocated: int
    reservable: int


@dataclass(slots=True, frozen=True)
class CPUData:
    cores: int
    system: float
    lavalink: float


@dataclass(slots=True, frozen=True)
class FrameData:
    sent: int
    nulled: int
    deficit: int


@dataclass(slots=True, frozen=True)
class StatsData:
    players: int
    playing: int
    uptime: int
    memory: MemoryData
    cpu: CPUData
    frames: FrameData | None


@dataclass(slots=True, frozen=True)
class IPBlockData:
    type: str
    size: str


@dataclass(slots=True, frozen=True)
class FailingAddressData:
    address: str
    timestamp: int
    time: str


@dataclass(slots=True, frozen=True)
class RoutePlannerData:
    type: str
    ip_block: IPBlockData
    failing_addresses: list[FailingAddressData]
    rotate_index: str | None
    ip_index: str | None
    current_address: str | None
    current_address_index: str | None
    block_index: str | None
