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
import random
from collections import deque
from typing import TYPE_CHECKING

from .enums import LoadResult
from .tracks import Search


if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

    from .tracks import Track


class Queue:
    """The default custom wavelink Queue designed specifically for :class:`~wavelink.Player`.

    .. note::

        :class:`~wavelink.Player` implements this queue by default. You can access it via ``Player.queue``.

    Supported Operations
    --------------------

    +--------------+--------------------------------------+---------------------------------------------------------------+
    | Operation    | Usage(s)                             | Description                                                   |
    +==============+======================================+===============================================================+
    | __repr__     | ``repr(queue)``, ``f"{queue!r}"``    | The official string representation of this queue.             |
    +--------------+--------------------------------------+---------------------------------------------------------------+
    | __bool__     | ``if queue``, ``bool(queue)``        | Bool check whether this queue has items or not.               |
    +--------------+--------------------------------------+---------------------------------------------------------------+
    | __len__      | ``len(queue)``                       | The amount of tracks in the queue.                            |
    +--------------+--------------------------------------+---------------------------------------------------------------+
    | __iter__     | ``for track in queue``               | Iterate over the queue. Does not change the queue.            |
    +--------------+--------------------------------------+---------------------------------------------------------------+
    | __reversed__ | ``reversed(queue)``                  | Return a reversed iterator of the queue.                      |
    +--------------+--------------------------------------+---------------------------------------------------------------+
    | __contains__ | ``track in queue``                   | Check whether a specific track is in the queue.               |
    +--------------+--------------------------------------+---------------------------------------------------------------+
    | __getitem__  | ``queue[0]``, ``queue[0:5]``         | Peek at a track or list of tracks. Does not change the queue. |
    +--------------+--------------------------------------+---------------------------------------------------------------+
    | __setitem__  | ``queue[0] = track``                 | Set a track in the queue at a specific index.                 |
    +--------------+--------------------------------------+---------------------------------------------------------------+
    | __delitem__  | ``del queue[0]``, ``del queue[0:5]`` | Delete a track, or multiple tracks, from the queue.           |
    +--------------+--------------------------------------+---------------------------------------------------------------+
    | __call__     | ``queue(track)``                     | Put a track in the queue. See: :meth:`.put`.                  |
    +--------------+--------------------------------------+---------------------------------------------------------------+

    Parameters
    ----------
    tracks: Iterable[:class:`~wavelink.Track`] | None
        An optional iterable of tracks to create the queue with. Defaults to ``None`` which creates an empty queue.
    """

    __slots__ = ("_getters", "_items")

    def __init__(self, tracks: Iterable[Track] | None = None) -> None:
        self._items: deque[Track] = deque(tracks or ())
        self._getters: deque[asyncio.Future[Track]] = deque()

    def __repr__(self) -> str:
        return f"Queue(size={len(self._items)})"

    def __bool__(self) -> bool:
        return bool(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[Track]:
        return iter(self._items)

    def __reversed__(self) -> Iterator[Track]:
        return reversed(self._items)

    def __contains__(self, track: object) -> bool:
        return track in self._items

    def __getitem__(self, index: int | slice) -> Track | list[Track]:
        if isinstance(index, slice):
            return list(self._items)[index]

        return self._items[index]

    def __setitem__(self, index: int, track: Track) -> None:
        self._items[index] = track

    def __delitem__(self, index: int | slice) -> None:
        if isinstance(index, slice):
            items = list(self._items)
            del items[index]

            self._items = deque(items)
            return

        del self._items[index]

    def __call__(self, item: Track | Search) -> None:
        self.put(item)

    @property
    def is_empty(self) -> bool:
        """Property returning a :class:`bool` indicating whether the queue is empty.

        Returns
        -------
        bool
        """
        return not self._items

    def clear(self) -> None:
        """Method to remove all items from the queue.

        .. note::

            This will not cancel any calls currently waiting for a track. E.g. :meth:`.get_wait`.
        """
        self._items.clear()

    def reset(self) -> None:
        """Method to reset the queue to its default state. This will remove all items from the queue.

        .. note::

            This will cancel any calls currently waiting for a track. E.g. :meth:`.get_wait`.
        """
        self.clear()

        for getter in self._getters:
            getter.cancel()

        self._getters.clear()

    def copy(self) -> Queue:
        """Method to create a shallow copy of the queue.

        Returns
        -------
        Queue
            A shallow copy of the queue.
        """
        return Queue(self._items)

    def _wake_getters(self) -> None:
        while self._items and self._getters:
            getter = self._getters.popleft()
            if getter.done():
                continue

            getter.set_result(self._items.popleft())

    def put(self, item: Track | Search) -> None:
        """Method to put an item into the end of the queue.

        If the item is a :class:`~wavelink.Search` only the first track is added, unless the result is a playlist, in
        which case every track in the playlist is added. To add every track from any :class:`~wavelink.Search` see:
        :meth:`.extend`.

        .. versionchanged:: 4.0.0

            This method now accepts a :class:`~wavelink.Search` and no longer accepts a list or the ``atomic`` parameter. Use
            :meth:`.extend` to add multiple tracks.

            This method no longer returns the number of tracks added.

        Parameters
        ----------
        item: :class:`~wavelink.Track` | :class:`~wavelink.Search`
            The item to enter into the queue. An empty :class:`~wavelink.Search` has no effect.
        """
        if isinstance(item, Search):
            return self.extend(item if item.result is LoadResult.playlist else item.tracks[:1])

        self._items.append(item)
        self._wake_getters()

    def prepend(self, item: Track | Search) -> None:
        """Method to put an item into the beginning of the queue.

        If the item is a :class:`~wavelink.Search` only the first track is added, unless the result is a playlist, in
        which case every track in the playlist is added in its original order.

        .. versionadded:: 4.0.0

        Parameters
        ----------
        item: :class:`~wavelink.Track` | :class:`~wavelink.Search`
            The item to enter into the queue. An empty :class:`~wavelink.Search` has no effect.
        """
        if isinstance(item, Search):
            return self.extend_prepend(item if item.result is LoadResult.playlist else item.tracks[:1])

        self._items.appendleft(item)
        self._wake_getters()

    def put_at(self, index: int, track: Track, /) -> None:
        """Method to put a track into the queue at a given index.

        .. note::

            This method doesn't replace the track at the index but rather inserts one there, similar to a list.

        Parameters
        ----------
        index: int
            The index to put the track at.
        track: :class:`~wavelink.Track`
            The track to put.
        """
        self._items.insert(index, track)
        self._wake_getters()

    def extend(self, tracks: Iterable[Track] | Search) -> None:
        """Method to put multiple tracks into the end of the queue.

        Unlike :meth:`.put`, every track is added when a :class:`~wavelink.Search` is passed.

        .. versionadded:: 4.0.0

        Parameters
        ----------
        tracks: Iterable[:class:`~wavelink.Track`] | :class:`~wavelink.Search`
            The tracks to enter into the queue.
        """
        self._items.extend(list(tracks))
        self._wake_getters()

    def extend_prepend(self, tracks: Iterable[Track] | Search) -> None:
        """Method to put multiple tracks into the beginning of the queue. The tracks will keep their original order.

        Unlike :meth:`.prepend`, every track is added when a :class:`~wavelink.Search` is passed.

        .. versionadded:: 4.0.0

        Parameters
        ----------
        tracks: Iterable[:class:`~wavelink.Track`] | :class:`~wavelink.Search`
            The tracks to enter into the queue.
        """
        buffered = list(tracks)
        self._items.extendleft(reversed(buffered))
        self._wake_getters()

    async def get_wait(self) -> Track:
        """|coro|

        Method which returns the first :class:`~wavelink.Track` if one is present or waits indefinitely until one is.

        .. note::

            Similar to :class:`asyncio.Queue`, this method does not yield to the event loop if a track **is** available.
            If you are calling this method in a loop, make sure to await something else that does.

        Returns
        -------
        Track
            The track retrieved from the queue.
        """
        if self._items:
            return self._items.popleft()

        loop = asyncio.get_running_loop()
        getter: asyncio.Future[Track] = loop.create_future()
        self._getters.append(getter)

        try:
            return await getter
        except asyncio.CancelledError:
            if not getter.done():
                getter.cancel()

            elif not getter.cancelled():
                self._items.appendleft(getter.result())
                self._wake_getters()

            try:
                self._getters.remove(getter)
            except ValueError:
                pass

            raise

    def get(self) -> Track:
        """Method to retrieve a track from the left side of the queue. E.g. the first.

        This method does not block. To wait for a track see: :meth:`.get_wait`.

        .. versionchanged:: 4.0.0

            This method now raises :exc:`IndexError` instead of ``QueueEmpty``.

        Returns
        -------
        Track
            The track retrieved from the queue.

        Raises
        ------
        IndexError
            The queue was empty when retrieving a track.
        """
        return self.popleft()

    def peek(self, index: int = 0) -> Track:
        """Method to peek at an item in the queue by index.

        .. note::

            This does not change the queue or remove the item.

        .. versionchanged:: 4.0.0

            This method now raises :exc:`IndexError` instead of ``QueueEmpty``.

        Parameters
        ----------
        index: int
            The index to peek at. Defaults to ``0`` which is the next item in the queue.

        Returns
        -------
        Track
            The track at the given index.

        Raises
        ------
        IndexError
            The queue was empty or no track exists at the given index.
        """
        if not self._items:
            raise IndexError("peek from an empty Queue")

        return self._items[index]

    def popleft(self) -> Track:
        """Method to remove and return the first track in the queue. This is equivalent to :meth:`.get`.

        .. versionadded:: 4.0.0

        Returns
        -------
        Track
            The track removed from the queue.

        Raises
        ------
        IndexError
            The queue was empty when retrieving a track.
        """
        if not self._items:
            raise IndexError("pop from an empty Queue")

        return self._items.popleft()

    def pop(self, index: int = -1) -> Track:
        """Method to remove and return a track in the queue by index.

        .. versionadded:: 4.0.0

        Parameters
        ----------
        index: int
            The index of the track to remove. Defaults to ``-1`` which is the last item in the queue.

        Returns
        -------
        Track
            The track removed from the queue.

        Raises
        ------
        IndexError
            The queue was empty or no track exists at the given index.
        """
        if not self._items:
            raise IndexError("pop from an empty Queue")

        size = len(self._items)
        resolved = index + size if index < 0 else index
        if resolved < 0 or resolved >= size:
            raise IndexError("Queue index out of range")

        if resolved == 0:
            return self._items.popleft()

        if resolved == size - 1:
            return self._items.pop()

        self._items.rotate(-resolved)
        item = self._items.popleft()
        self._items.rotate(resolved)
        return item

    def delete(self, index: int, /) -> None:
        """Method to delete an item in the queue by index.

        Parameters
        ----------
        index: int
            The index of the track to delete.

        Raises
        ------
        IndexError
            No track exists at the given index.
        """
        del self._items[index]

    def remove(self, track: Track, /, count: int | None = 1) -> int:
        """Method to remove a specific track from the queue up to a given count or all instances.

        .. note::

            This method starts from the left hand side of the queue E.g. the beginning.

        .. warning::

            Setting count to ``<= 0`` is equivalent to setting it to ``1``.

        Parameters
        ----------
        track: :class:`~wavelink.Track`
            The track to remove from the queue.
        count: int | None
            The amount of times to remove the track from the queue. Defaults to ``1``.
            If set to ``None`` this will remove all instances of the track.

        Returns
        -------
        int
            The amount of times the track was removed from the queue. ``0`` if the track was not found.
        """
        limit = len(self._items) if count is None else max(1, count)
        items: deque[Track] = deque()
        removed = 0

        for item in self._items:
            if removed < limit and item == track:
                removed += 1
            else:
                items.append(item)

        self._items = items
        return removed

    def index(self, track: Track, /) -> int:
        """Method which returns the index of the first occurrence of a :class:`~wavelink.Track` in the queue.

        Parameters
        ----------
        track: :class:`~wavelink.Track`
            The track to search the index for.

        Returns
        -------
        int
            The index of the track in the queue.

        Raises
        ------
        ValueError
            The track was not found in the queue.
        """
        return self._items.index(track)

    def swap(self, first: int, second: int, /) -> None:
        """Method to swap two items in the queue by index.

        Parameters
        ----------
        first: int
            The first index to swap with.
        second: int
            The second index to swap with.

        Raises
        ------
        IndexError
            No track exists at the given index.
        """
        self._items[first], self._items[second] = self._items[second], self._items[first]

    def shuffle(self) -> None:
        """Method to shuffle the queue in place. This does **not** return anything."""
        if len(self._items) < 2:
            return

        items = list(self._items)
        random.shuffle(items)
        self._items = deque(items)

    def to_list(self) -> list[Track]:
        """Method which returns the tracks in the queue as a :class:`list`. Changing the list does not change the queue.

        .. versionadded:: 4.0.0

        Returns
        -------
        list[Track]
            The tracks in the queue.
        """
        return list(self._items)
