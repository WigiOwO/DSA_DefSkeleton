"""Unit tests for the hand-built Stack and StackParkingLot (Case Study #1)."""

import pytest

from logic.stack import Stack, StackParkingLot


def fixed_clock() -> str:
    return "12:00:00"


def test_stack_lifo_operations() -> None:
    stack = Stack[int](capacity=3)
    assert stack.is_empty()
    stack.push(10)
    stack.push(20)
    stack.push(30)
    assert stack.is_full()
    assert stack.peek() == 30
    assert stack.pop() == 30
    assert stack.pop() == 20
    assert stack.pop() == 10
    assert stack.is_empty()

    with pytest.raises(IndexError):
        stack.pop()


def test_stack_parking_lot_full_car_1_departs() -> None:
    """Section 5 example: lot is full, car #1 leaves -> #10..#2 exit, #1 leaves, re-enter."""
    lot = StackParkingLot()
    for _ in range(10):
        admitted, _, _ = lot.arrive(timestamp_provider=fixed_clock)
        assert admitted

    assert lot.is_full()
    admitted_extra, car_extra, full_events = lot.arrive(timestamp_provider=fixed_clock)
    assert not admitted_extra
    assert car_extra is None
    assert full_events[0].action == "LOT FULL"

    departed, events = lot.depart(1, timestamp_provider=fixed_clock)
    assert departed

    # 9 cars exit (10..2) + target #1 exits + 9 cars re-enter (2..10) = 19 events.
    assert len(events) == 19
    exit_ids = [event.car_id for event in events[:9]]
    assert exit_ids == [10, 9, 8, 7, 6, 5, 4, 3, 2]
    assert all(event.action == "EXIT" for event in events[:10])
    assert events[9].car_id == 1
    assert events[9].reason == "departed"

    reenter_ids = [event.car_id for event in events[10:]]
    assert reenter_ids == [2, 3, 4, 5, 6, 7, 8, 9, 10]
    assert all(event.action == "ENTER" for event in events[10:])

    # Remaining cars keep their original order from slot 1 upward.
    remaining_ids = [car.car_id for car in lot.get_slots() if car is not None]
    assert remaining_ids == [2, 3, 4, 5, 6, 7, 8, 9, 10]

    # Sequential IDs continue at #11, never reused.
    admitted_11, car_11, _ = lot.arrive(timestamp_provider=fixed_clock)
    assert admitted_11
    assert car_11 is not None
    assert car_11.car_id == 11
