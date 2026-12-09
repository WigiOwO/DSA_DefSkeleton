"""Shared data models and formatting helpers for the parking lot case studies."""

from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Optional


# Fallback model list used when assets/cars/ has no sprite PNGs.
DEFAULT_CAR_MODELS: list[str] = [
    "F1",
    "Supra",
    "Lamborghini",
    "Ferrari",
    "BMW",
    "Porsche",
    "McLaren",
    "GT-R",
    "Mustang",
    "Corvette",
]


def default_timestamp() -> str:
    """Return the current wall-clock time formatted as HH:MM:SS."""
    return datetime.now().strftime("%H:%M:%S")


@dataclass(frozen=True)
class Car:
    """Represents a parked car with a unique sequential ID and model name."""

    car_id: int
    model: str


@dataclass(frozen=True)
class ParkingEvent:
    """Single entry recorded in the live parking lot activity log."""

    timestamp: str
    car_id: Optional[int]
    model: str
    action: str
    reason: str

    def format_line(self) -> str:
        """Format the log entry as: time + car # + model + ENTER/EXIT + reason."""
        if self.car_id is None:
            return f"{self.timestamp} | {self.action} | {self.reason}"
        return f"{self.timestamp} | Car #{self.car_id} | {self.model} | {self.action} | {self.reason}"


TimestampProvider = Callable[[], str]
