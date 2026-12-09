"""Hand-built Stack data structure and Stack-based Parking Lot (Case Study #1).

No pygame imports are allowed in this module.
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


class Stack(Generic[ItemType]):
    """Last-In, First-Out (LIFO) stack backed by a plain Python list.

    The end of `_items` represents the top of the stack, so push and pop both
    operate in O(1) time without using any standard-library queue/deque types.
    """

    def __init__(self, capacity: Optional[int] = None) -> None:
        if capacity is not None and capacity <= 0:
            raise ValueError("Stack capacity must be positive.")
        self._capacity: Optional[int] = capacity
        self._items: list[ItemType] = []

    @property
    def capacity(self) -> Optional[int]:
        """Maximum number of items allowed, or None if unbounded."""
        return self._capacity

    def is_empty(self) -> bool:
        """Return True if the stack holds zero items."""
        return len(self._items) == 0

    def is_full(self) -> bool:
        """Return True if a bounded stack has reached its capacity."""
        return self._capacity is not None and len(self._items) >= self._capacity

    def size(self) -> int:
        """Return the current number of items on the stack."""
        return len(self._items)

    def push(self, item: ItemType) -> None:
        """Place an item on top of the stack."""
        if self.is_full():
            raise OverflowError("Cannot push onto a full stack.")
        self._items.append(item)

    def pop(self) -> ItemType:
        """Remove and return the item at the top of the stack."""
        if self.is_empty():
            raise IndexError("Cannot pop from an empty stack.")
        return self._items.pop()

    def peek(self) -> ItemType:
        """Return the top item without removing it."""
        if self.is_empty():
            raise IndexError("Cannot peek at an empty stack.")
        return self._items[-1]

    def clear(self) -> None:
        """Remove all items from the stack."""
        self._items.clear()

    def to_list(self) -> list[ItemType]:
        """Return a copy of the items ordered from bottom (index 0) to top."""
        return list(self._items)

    def __len__(self) -> int:
        return len(self._items)


class StackParkingLot:
    """10-slot single-opening parking lot governed by Stack (LIFO) rules.

    Slot 1 (index 0) sits at the dead end; the top of the stack sits nearest the
    single entrance/exit gate. Any car parked on top of a departing car must exit
    into a temporary holding stack and re-enter after the target car leaves.
    """

    LOT_CAPACITY: int = 10

    def __init__(self, car_models: Optional[Sequence[str]] = None) -> None:
        models = list(car_models) if car_models else list(DEFAULT_CAR_MODELS)
        if not models:
            raise ValueError("At least one car model is required.")
        self._car_models: list[str] = models
        self._lot_stack: Stack[Car] = Stack(capacity=self.LOT_CAPACITY)
        self._temp_stack: Stack[Car] = Stack(capacity=self.LOT_CAPACITY)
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
        return self._lot_stack.size()

    def is_full(self) -> bool:
        """Return True when all 10 parking slots are occupied."""
        return self._lot_stack.is_full()

    def get_slots(self) -> list[Optional[Car]]:
        """Return 10 slots ordered from dead end (slot 1) to gate (slot 10)."""
        parked_cars = self._lot_stack.to_list()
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
        """Admit a new car if a slot is open, or log a Lot Full note otherwise."""
        if self._lot_stack.is_full():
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

        self._lot_stack.push(new_car)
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
        """Remove target_car_id by popping any blocking cars on top of it first.

        Every exit and re-entry is logged, including cars that only move out
        temporarily to unblock the departing car.
        """
        parked_ids = {car.car_id for car in self._lot_stack.to_list()}
        if target_car_id not in parked_ids:
            return False, []

        new_events: list[ParkingEvent] = []

        # Step 1: Pop every car parked on top of the target car into temp_stack.
        # Because the lot is a single-opening stack, these blocking cars cannot
        # stay inside while a car deeper in the lane exits.
        while self._lot_stack.peek().car_id != target_car_id:
            blocking_car = self._lot_stack.pop()
            self._temp_stack.push(blocking_car)
            new_events.append(
                self._record_event(
                    timestamp_provider=timestamp_provider,
                    car_id=blocking_car.car_id,
                    model=blocking_car.model,
                    action="EXIT",
                    reason=f"moved out to unblock car #{target_car_id}",
                )
            )

        # Step 2: Pop the target car itself; it leaves permanently.
        departing_car = self._lot_stack.pop()
        new_events.append(
            self._record_event(
                timestamp_provider=timestamp_provider,
                car_id=departing_car.car_id,
                model=departing_car.model,
                action="EXIT",
                reason="departed",
            )
        )

        # Step 3: Pop cars back from temp_stack onto lot_stack, restoring their
        # original relative order while shifting down by one slot.
        while not self._temp_stack.is_empty():
            returning_car = self._temp_stack.pop()
            self._lot_stack.push(returning_car)
            new_events.append(
                self._record_event(
                    timestamp_provider=timestamp_provider,
                    car_id=returning_car.car_id,
                    model=returning_car.model,
                    action="ENTER",
                    reason="re-entered",
                )
            )

        return True, new_events

    def reset(self) -> None:
        """Clear all parked cars, logs, and reset sequential numbering."""
        self._lot_stack.clear()
        self._temp_stack.clear()
        self._logs.clear()
        self._next_car_id = 1
        self._model_index = 0
