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

__title__ = "WaveLink"
__author__ = "PythonistaGuild, EvieePy"
__license__ = "MIT"
__copyright__ = "Copyright 2019-Present (c) PythonistaGuild, EvieePy"
__version__ = "4.0.0a"

from . import utils as utils
from .data import *
from .enums import *
from .events import *
from .exceptions import *
from .helpers import *
from .node import MusicBot as MusicBot, Node as Node, Pool as Pool, Route as Route
from .player import Player as Player
from .queue import Queue as Queue
from .tracks import (
    Album as Album,
    Artist as Artist,
    Playlist as Playlist,
    PlaylistInfo as PlaylistInfo,
    Search as Search,
    Track as Track,
)
from .utils import ExtrasNamespace as ExtrasNamespace
