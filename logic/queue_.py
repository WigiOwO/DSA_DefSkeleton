"""Hand-built Queue data structure and Queue-based Parking Lot (Case Study #2).

No pygame imports or standard-library queue/deque helpers are used here.
"""

from typing import Generic, Optional, Sequence, TypeVar

from logic.parking_types import (
    DEFAULT_CAR_MODELS,
    Car,
    ParkingEvent,
    TimestampProvider,
    default_timestamp,
)

ItemType = TypeVar("ItemType")


class QueueNode(Generic[ItemType]):
    """Singly-linked node used as the building block of the Queue."""

    def __init__(
        self,
        value: ItemType,
        next_node: Optional["QueueNode[ItemType]"] = None,
    ) -> None:
        self.value: ItemType = value
        self.next_node: Optional[QueueNode[ItemType]] = next_node


class Queue(Generic[ItemType]):
    """First-In, First-Out (FIFO) queue built from singly-linked QueueNodes.

    Maintaining explicit `head` (front) and `tail` (back) pointers lets both
    enqueue and dequeue run in O(1) time without collections.deque.
    """

    def __init__(self, capacity: Optional[int] = None) -> None:
        if capacity is not None and capacity <= 0:
            raise ValueError("Queue capacity must be positive.")
        self._capacity: Optional[int] = capacity
        self._head: Optional[QueueNode[ItemType]] = None
        self._tail: Optional[QueueNode[ItemType]] = None
        self._count: int = 0

    @property
    def capacity(self) -> Optional[int]:
        """Maximum number of items allowed, or None if unbounded."""
        return self._capacity

    def is_empty(self) -> bool:
        """Return True if the queue holds zero items."""
        return self._count == 0

    def is_full(self) -> bool:
        """Return True if a bounded queue has reached its capacity."""
        return self._capacity is not None and self._count >= self._capacity

    def size(self) -> int:
        """Return the current number of items in the queue."""
        return self._count

    def enqueue(self, item: ItemType) -> None:
        """Add an item to the back (tail) of the queue."""
        if self.is_full():
            raise OverflowError("Cannot enqueue into a full queue.")
        new_node = QueueNode(value=item)
        if self._tail is None:
            self._head = new_node
            self._tail = new_node
        else:
            self._tail.next_node = new_node
            self._tail = new_node
        self._count += 1

    def dequeue(self) -> ItemType:
        """Remove and return the item at the front (head) of the queue."""
        if self._head is None:
            raise IndexError("Cannot dequeue from an empty queue.")
        front_node = self._head
        self._head = front_node.next_node
        if self._head is None:
            self._tail = None
        self._count -= 1
        return front_node.value

    def peek(self) -> ItemType:
        """Return the front item without removing it."""
        if self._head is None:
            raise IndexError("Cannot peek at an empty queue.")
        return self._head.value

    def clear(self) -> None:
        """Remove all items from the queue."""
        self._head = None
        self._tail = None
        self._count = 0

    def to_list(self) -> list[ItemType]:
        """Return a copy of the items ordered from front (index 0) to back."""
        items: list[ItemType] = []
        current_node = self._head
        while current_node is not None:
            items.append(current_node.value)
            current_node = current_node.next_node
        return items

    def __len__(self) -> int:
        return self._count


class QueueParkingLot:
    """10-slot parking lot governed by Queue (FIFO) rules.

    Slot 1 (index 0) is the front of the queue at the exit opening; new arrivals
    join at the back-most free slot.
    - When the front car leaves, cars behind it simply shift up without exiting.
    - When a middle car leaves (e.g., car 4), cars ahead of it (1, 2, 3) exit
      first, then re-enter at the front in their original order while cars
      behind the departed car shift up to fill the gap.
    """

    LOT_CAPACITY: int = 10

    def __init__(self, car_models: Optional[Sequence[str]] = None) -> None:
        models = list(car_models) if car_models else list(DEFAULT_CAR_MODELS)
        if not models:
            raise ValueError("At least one car model is required.")
        self._car_models: list[str] = models
        self._lot_queue: Queue[Car] = Queue(capacity=self.LOT_CAPACITY)
        self._temp_queue: Queue[Car] = Queue(capacity=self.LOT_CAPACITY)
        self._tail_queue: Queue[Car] = Queue(capacity=self.LOT_CAPACITY)
        self._logs: list[ParkingEvent] = []
        self._next_car_id: int = 1
        self._model_index: int = 0

    @property
    def logs(self) -> list[ParkingEvent]:
        """Return a copy of all logged parking events in chronological order."""
        return list(self._logs)

    @property
    def occupied_count(self) -> int:
        """Return how many cars are currently parked in the lot."""
        return self._lot_queue.size()

    def is_full(self) -> bool:
        """Return True when all 10 parking slots are occupied."""
        return self._lot_queue.is_full()

    def get_slots(self) -> list[Optional[Car]]:
        """Return 10 slots ordered from front/gate (slot 1) to back (slot 10)."""
        parked_cars = self._lot_queue.to_list()
        empty_slots = self.LOT_CAPACITY - len(parked_cars)
        return list(parked_cars) + [None] * empty_slots

    def _record_event(
        self,
        timestamp_provider: TimestampProvider,
        car_id: Optional[int],
        model: str,
        action: str,
        reason: str,
    ) -> ParkingEvent:
        """Create and append a ParkingEvent to the log."""
        event = ParkingEvent(
            timestamp=timestamp_provider(),
            car_id=car_id,
            model=model,
            action=action,
            reason=reason,
        )
        self._logs.append(event)
        return event

    def arrive(
        self, timestamp_provider: TimestampProvider = default_timestamp
    ) -> tuple[bool, Optional[Car], list[ParkingEvent]]:
        """Admit a new car at the back of the queue, or log Lot Full if full."""
        if self._lot_queue.is_full():
            event = self._record_event(
                timestamp_provider=timestamp_provider,
                car_id=None,
                model="-",
                action="LOT FULL",
                reason="Cannot admit new car (all 10 slots occupied)",
            )
            return False, None, [event]

        model_name = self._car_models[self._model_index % len(self._car_models)]
        new_car = Car(car_id=self._next_car_id, model=model_name)
        self._next_car_id += 1
        self._model_index += 1

        self._lot_queue.enqueue(new_car)
        event = self._record_event(
            timestamp_provider=timestamp_provider,
            car_id=new_car.car_id,
            model=new_car.model,
            action="ENTER",
            reason="arrived",
        )
        return True, new_car, [event]

    def depart(
        self,
        target_car_id: int,
        timestamp_provider: TimestampProvider = default_timestamp,
    ) -> tuple[bool, list[ParkingEvent]]:
        """Remove target_car_id according to FIFO queue rules.

        If the target car is at the front of the queue, only it exits and all
        cars behind it shift forward with no exit/re-enter log entries.
        If cars stand ahead of the target car, those blocking cars exit into
        temp_queue, the target car leaves, and the blocking cars re-enter at
        the front in their original order while rear cars shift forward.
        """
        parked_ids = {car.car_id for car in self._lot_queue.to_list()}
        if target_car_id not in parked_ids:
            return False, []

        new_events: list[ParkingEvent] = []

        # Step 1: Dequeue any cars in front of the target car.
        # If the target is already at the front (slot 1), this loop does nothing.
        while self._lot_queue.peek().car_id != target_car_id:
            blocking_car = self._lot_queue.dequeue()
            self._temp_queue.enqueue(blocking_car)
            new_events.append(
                self._record_event(
                    timestamp_provider=timestamp_provider,
                    car_id=blocking_car.car_id,
                    model=blocking_car.model,
                    action="EXIT",
                    reason=f"moved out to unblock car #{target_car_id}",
                )
            )

        # Step 2: Dequeue the target car itself; it leaves permanently.
        departing_car = self._lot_queue.dequeue()
        new_events.append(
            self._record_event(
                timestamp_provider=timestamp_provider,
                car_id=departing_car.car_id,
                model=departing_car.model,
                action="EXIT",
                reason="departed",
            )
        )

        # Step 3: If cars had to exit temporarily, put them back at the FRONT
        # in their original order. Remaining cars behind the gap simply shift up
        # inside the lot (stored briefly in tail_queue without logging exit/entry).
        if not self._temp_queue.is_empty():
            while not self._lot_queue.is_empty():
                self._tail_queue.enqueue(self._lot_queue.dequeue())

            while not self._temp_queue.is_empty():
                returning_car = self._temp_queue.dequeue()
                self._lot_queue.enqueue(returning_car)
                new_events.append(
                    self._record_event(
                        timestamp_provider=timestamp_provider,
                        car_id=returning_car.car_id,
                        model=returning_car.model,
                        action="ENTER",
                        reason="re-entered",
                    )
                )

            while not self._tail_queue.is_empty():
                self._lot_queue.enqueue(self._tail_queue.dequeue())

        return True, new_events

    def reset(self) -> None:
        """Clear all parked cars, logs, and reset sequential numbering."""
        self._lot_queue.clear()
        self._temp_queue.clear()
        self._tail_queue.clear()
        self._logs.clear()
        self._next_car_id = 1
        self._model_index = 0
