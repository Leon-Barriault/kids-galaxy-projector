"""Application use case for the manager room-health view."""

from app.domain.room_health import RoomHealthSnapshot
from app.ports import EventPublisher, RoomHealthRecorder


class GetRoomHealthUseCase:
    def __init__(
        self,
        recorder: RoomHealthRecorder,
        publisher: EventPublisher,
        clock_now,
    ):
        self._recorder = recorder
        self._publisher = publisher
        self._clock_now = clock_now

    def execute(self) -> RoomHealthSnapshot:
        wall_listeners = int(getattr(self._publisher, "subscriber_count", 0) or 0)
        return self._recorder.snapshot(wall_listeners=wall_listeners, now=self._clock_now())
