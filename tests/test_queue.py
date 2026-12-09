"""Unit tests for the hand-built Queue and QueueParkingLot (Case Study #2)."""

import pytest

from logic.queue_ import Queue, QueueParkingLot


def fixed_clock() -> str:
    return "12:00:00"


def test_queue_fifo_operations() -> None:
    queue = Queue[str](capacity=2)
    assert queue.is_empty()
    queue.enqueue("A")
    queue.enqueue("B")
    assert queue.is_full()
    assert queue.peek() == "A"
    assert queue.dequeue() == "A"
    assert queue.dequeue() == "B"
    assert queue.is_empty()

    with pytest.raises(IndexError):
        queue.dequeue()


def test_queue_front_car_leaves_shifts_without_extra_logs() -> None:
    """Section 5 example: car #1 leaves -> remaining cars shift up with no logs."""
    lot = QueueParkingLot()
    for _ in range(5):
        lot.arrive(timestamp_provider=fixed_clock)

    departed, events = lot.depart(1, timestamp_provider=fixed_clock)
    assert departed
    assert len(events) == 1
    assert events[0].car_id == 1
    assert events[0].action == "EXIT"
    assert events[0].reason == "departed"

    remaining_ids = [car.car_id for car in lot.get_slots() if car is not None]
    assert remaining_ids == [2, 3, 4, 5]


def test_queue_car_4_leaves_front_cars_exit_and_reenter_in_order() -> None:
    """Section 5 example: car #4 leaves -> #1, #2, #3 exit, #4 leaves, #1..#3 re-enter at front."""
    lot = QueueParkingLot()
    for _ in range(6):
        lot.arrive(timestamp_provider=fixed_clock)

    departed, events = lot.depart(4, timestamp_provider=fixed_clock)
    assert departed

    # 3 blocking exits (1,2,3) + car 4 exit + 3 re-entries (1,2,3) = 7 events.
    assert len(events) == 7
    assert [(event.car_id, event.action) for event in events] == [
        (1, "EXIT"),
        (2, "EXIT"),
        (3, "EXIT"),
        (4, "EXIT"),
        (1, "ENTER"),
        (2, "ENTER"),
        (3, "ENTER"),
    ]

    remaining_ids = [car.car_id for car in lot.get_slots() if car is not None]
    assert remaining_ids == [1, 2, 3, 5, 6]


def test_queue_lot_full_and_sequential_ids() -> None:
    lot = QueueParkingLot()
    for _ in range(10):
        admitted, _, _ = lot.arrive(timestamp_provider=fixed_clock)
        assert admitted

    admitted_extra, _, events = lot.arrive(timestamp_provider=fixed_clock)
    assert not admitted_extra
    assert events[0].action == "LOT FULL"

    lot.depart(1, timestamp_provider=fixed_clock)
    admitted_11, car_11, _ = lot.arrive(timestamp_provider=fixed_clock)
    assert admitted_11
    assert car_11 is not None
    assert car_11.car_id == 11
