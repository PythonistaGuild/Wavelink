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


class WavelinkException(Exception): ...


class HTTPException(Exception):
    def __init__(self, msg: str = "", /, *, status: int) -> None:
        super().__init__(msg or "")
        self.status = status


class LavalinkError(Exception):
    def __init__(self, msg: str = "", /, *, data: ErrorRespT) -> None:
        super().__init__(f"{msg or data['error']}: {data}")
        self.timestamp = data["timestamp"]
        self.status = data["status"]
        self.error = data["error"]
        self.trace = data.get("trace")
        self.message = data["message"]
        self.path = data["path"]


class NodeError(WavelinkException): ...


class NodeDisconnectedError(NodeError): ...


class NodeNotFound(NodeError): ...


class PlayerError(WavelinkException): ...


class InvalidPlayerState(PlayerError): ...


class InvalidTrackError(PlayerError): ...


class PoolClosedError(WavelinkException): ...


class TrackException(WavelinkException):
    def __init__(self, msg: str = "", /, *, data: TrackExceptionT) -> None:
        super().__init__(msg or data["message"] or data["cause"])
        self.message = data["message"]
        self.severity = data["severity"]
        self.cause = data["cause"]
        self.trace = data.get("causeStackTrace")
