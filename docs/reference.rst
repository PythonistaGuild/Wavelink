.. _refernce:

.. currentmodule:: wavelink


API Reference
#############


Utility and Miscellaneous
=========================

Event Reference
---------------

Wavelink events are dispatched when certain events happen in Lavalink and Wavelink. All events must be coroutines.

Events are dispatched via your library and as such can be used with its listener syntax. Every event receives a single
payload, containing the information related to the event.

.. note::

    Events can only be dispatched when the :class:`Node` has a ``Client``. Pass ``client=`` when creating your
    :class:`Node` to receive every event; otherwise events will not be dispatched until the first :class:`Player` is
    created.

**Example**

An event listener in a cog.

.. code-block:: python3

    @commands.Cog.listener()
    async def on_wavelink_node_ready(self, payload: wavelink.NodeReadyPayload) -> None:
        print(f"Node {payload.node!r} is ready!")

Table Reference
^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1

   * - Type
     - Event
     - Payload
   * - :attr:`EventType.NodeReady`
     - :func:`on_wavelink_node_ready`
     - :class:`NodeReadyPayload`
   * - :attr:`EventType.NodeStats`
     - :func:`on_wavelink_node_stats`
     - :class:`NodeStatsPayload`
   * - :attr:`EventType.PlayerUpdate`
     - :func:`on_wavelink_player_update`
     - :class:`PlayerUpdatePayload`
   * - :attr:`EventType.TrackEnd`
     - :func:`on_wavelink_track_end`
     - :class:`TrackEndPayload`
   * - :attr:`EventType.TrackException`
     - :func:`on_wavelink_track_exception`
     - :class:`TrackExceptionPayload`
   * - :attr:`EventType.TrackStart`
     - :func:`on_wavelink_track_start`
     - :class:`TrackStartPayload`
   * - :attr:`EventType.TrackStuck`
     - :func:`on_wavelink_track_stuck`
     - :class:`TrackStuckPayload`
   * - :attr:`EventType.WebsocketClosed`
     - :func:`on_wavelink_websocket_closed`
     - :class:`WebsocketClosedPayload`

Events
^^^^^^

.. py:function:: on_wavelink_node_ready(payload: wavelink.NodeReadyPayload) -> None
    :async:

    Event dispatched when a :class:`Node` has successfully connected to Lavalink and is ready to use.

    This event can be dispatched many times throughout your bots lifetime, as it is also dispatched when Wavelink
    successfully reconnects to your node in the event of a disconnect. You can use ``payload.resumed`` to check whether the
    previous session was resumed.

    :param wavelink.NodeReadyPayload payload: The payload containing the node and its session information.

.. py:function:: on_wavelink_node_stats(payload: wavelink.NodeStatsPayload) -> None
    :async:

    Event dispatched when Lavalink sends updated statistics for a :class:`Node`. Lavalink sends these once every minute.

    This event is not dispatched when using :meth:`Node.fetch_stats`.

    .. versionchanged:: 4.0.0

        This event was renamed from ``on_wavelink_stats_update``.

    :param wavelink.NodeStatsPayload payload: The payload containing the node and its updated stats.

.. py:function:: on_wavelink_player_update(payload: wavelink.PlayerUpdatePayload) -> None
    :async:

    Event dispatched when Lavalink sends the latest state of a :class:`Player`, including its position and ping.

    This event is dispatched periodically for each player. The interval between updates can be configured with
    ``playerUpdateInterval`` in your Lavalink ``application.yml``.

    .. note::

        If you only need the position of the current track, use :attr:`Player.position` instead, which is estimated between
        updates.

    :param wavelink.PlayerUpdatePayload payload: The payload containing the latest state of the player.

.. py:function:: on_wavelink_track_end(payload: wavelink.TrackEndPayload) -> None
    :async:

    Event dispatched when a track ends for any reason. This includes when a track is stopped, skipped, replaced or fails to
    load.

    .. warning::

        You should check the reason the track ended before playing another track in this event; otherwise you may replace a
        track which has already been started. See: :meth:`TrackEndReason.may_start_next`.

    :param wavelink.TrackEndPayload payload: The payload containing the track and the reason it ended.

.. py:function:: on_wavelink_track_exception(payload: wavelink.TrackExceptionPayload) -> None
    :async:

    Event dispatched when an exception occurs on Lavalink while playing a track. E.g. when the track is unavailable.

    You can use ``payload.exception`` to determine the cause and severity of the exception.

    :param wavelink.TrackExceptionPayload payload: The payload containing the track and the exception received.

.. py:function:: on_wavelink_track_start(payload: wavelink.TrackStartPayload) -> None
    :async:

    Event dispatched when a track starts playing.

    .. note::

        It is preferred to use this event when sending feedback about the now playing track etc.

    :param wavelink.TrackStartPayload payload: The payload containing the track that started.

.. py:function:: on_wavelink_track_stuck(payload: wavelink.TrackStuckPayload) -> None
    :async:

    Event dispatched when a track gets stuck while playing. This occurs when the track has not provided any audio for longer
    than the threshold set on Lavalink.

    You may want to skip the track when receiving this event. See: :meth:`Player.skip`.

    :param wavelink.TrackStuckPayload payload: The payload containing the track and the threshold that was exceeded.

.. py:function:: on_wavelink_websocket_closed(payload: wavelink.WebsocketClosedPayload) -> None
    :async:

    Event dispatched when the websocket between Lavalink and the Discord voice server is closed.

    This can happen for various reasons, including when the player is disconnected or moved. Close codes in the ``4000``
    range usually indicate a problem. See: the :ddocs:`Discord Documentation <topics/opcodes-and-status-codes#voice>` for the
    list of close codes.

    .. note::

        This is **not** the same as the websocket between Wavelink and Lavalink being closed.

    :param wavelink.WebsocketClosedPayload payload: The payload containing the close code and reason.

Payloads
^^^^^^^^

.. attributetable:: NodeReadyPayload

.. autoclass:: NodeReadyPayload
    :members:

.. attributetable:: NodeStatsPayload

.. autoclass:: NodeStatsPayload
    :members:

.. attributetable:: PlayerUpdatePayload

.. autoclass:: PlayerUpdatePayload
    :members:

.. attributetable:: TrackEndPayload

.. autoclass:: TrackEndPayload
    :members:

.. attributetable:: TrackExceptionPayload

.. autoclass:: TrackExceptionPayload
    :members:

.. attributetable:: TrackStartPayload

.. autoclass:: TrackStartPayload
    :members:

.. attributetable:: TrackStuckPayload

.. autoclass:: TrackStuckPayload
    :members:

.. attributetable:: WebsocketClosedPayload

.. autoclass:: WebsocketClosedPayload
    :members:


Strategy Helpers
----------------

.. attributetable:: RecommendationStrategy

.. autoclass:: RecommendationStrategy
    :members:

.. attributetable:: DefaultRecommendationStrategy

.. autoclass:: DefaultRecommendationStrategy
    :members:

Enums
-----

.. attributetable:: AutoPlay

.. autoclass:: AutoPlay
    :members:

.. attributetable:: EventType

.. autoclass:: EventType
    :members:

.. attributetable:: LoadResult

.. autoclass:: LoadResult
    :members:

.. attributetable:: Source

.. autoclass:: Source
    :members:

.. attributetable:: TrackEndReason

.. autoclass:: TrackEndReason
    :members:

Data
----

.. attributetable:: CPUData

.. autoclass:: CPUData
    :members:

.. attributetable:: FailingAddressData

.. autoclass:: FailingAddressData
    :members:

.. attributetable:: FrameData

.. autoclass:: FrameData
    :members:

.. attributetable:: IPBlockData

.. autoclass:: IPBlockData
    :members:

.. attributetable:: MemoryData

.. autoclass:: MemoryData
    :members:

.. attributetable:: RoutePlannerData

.. autoclass:: RoutePlannerData
    :members:

.. attributetable:: StatsData

.. autoclass:: StatsData
    :members:

Core
====

Music Bot
---------

Nodes
-----

Player
------

.. attributetable:: Player

.. autoclass:: Player
    :members:


Search and Tracks
-----------------

.. attributetable:: Search

.. autoclass:: Search
    :members:

.. attributetable:: Track

.. autoclass:: Track
    :members:

.. attributetable:: Playlist

.. autoclass:: Playlist
    :members:

.. attributetable:: PlaylistInfo

.. autoclass:: PlaylistInfo
    :members:

.. attributetable:: Album

.. autoclass:: Album
    :members:

.. attributetable:: Artist

.. autoclass:: Artist
    :members:

Queue
-----

.. attributetable:: Queue

.. autoclass:: Queue
    :members:


Exceptions
==========

.. autoexception:: WavelinkException()
    :members:

.. autoexception:: NodeError()
    :members:

.. autoexception:: NodeDisconnectedError()
    :members:

.. autoexception:: NodeNotFound()
    :members:

.. autoexception:: PlayerError()
    :members:

.. autoexception:: InvalidPlayerState()
    :members:

.. autoexception:: InvalidTrackError()
    :members:

.. autoexception:: PoolClosedError()
    :members:

.. autoexception:: TrackException()
    :members:

.. autoexception:: HTTPException()
    :members:

.. autoexception:: LavalinkError()
    :members:


Exception Hierarchy
-------------------

.. exception_hierarchy::

    - :exc:`WavelinkException`
        - :exc:`NodeError`
            - :exc:`NodeDisconnectedError`
            - :exc:`NodeNotFound`
        - :exc:`PlayerError`
            - :exc:`InvalidPlayerState`
            - :exc:`InvalidTrackError`
        - :exc:`PoolClosedError`
        - :exc:`TrackException`
        - :exc:`HTTPException`
        - :exc:`LavalinkError`
