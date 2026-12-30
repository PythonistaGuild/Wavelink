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

from typing import TYPE_CHECKING, TypedDict


if TYPE_CHECKING:
    import aiohttp

    from .._lib import Client, commands
    from ..helpers import InactivityStrategy


class NodeOptionsT(TypedDict, total=False):
    client: Client | commands.Bot
    identifier: str
    http_session: aiohttp.ClientSession | None
    reconnect: bool
    max_reconnects: int | None
    resume: bool
    resume_timeout: int
    heartbeat: float
    request_timeout: float | None
    inactivity_strategy: InactivityStrategy | type[InactivityStrategy] | None
