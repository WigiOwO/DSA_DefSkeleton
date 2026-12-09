"""Towers of Hanoi core game logic (Case Study #5).

Uses three hand-built Stack instances to represent the three pegs.
No pygame imports are allowed in this module.
"""

from typing import Optional

from logic.stack import Stack


class HanoiGame:
    """Interactive Towers of Hanoi puzzle for 1 to 10 disks.

    Disks are numbered 1 (smallest) through `disk_count` (largest). All disks
    start on Peg 1 (index 0) and the goal is to move the entire tower to
    Peg 3 (index 2) without ever placing a larger disk onto a smaller one.
    """

    MIN_DISKS: int = 1
    MAX_DISKS: int = 10
    PEG_COUNT: int = 3
    START_PEG_INDEX: int = 0
    TARGET_PEG_INDEX: int = 2

    def __init__(self, disk_count: int = 3) -> None:
        self._disk_count: int = self._validate_disk_count(disk_count)
        self._pegs: list[Stack[int]] = [
            Stack[int](capacity=self.MAX_DISKS) for _ in range(self.PEG_COUNT)
        ]
        self._move_count: int = 0
        self.reset(self._disk_count)

    @classmethod
    def _validate_disk_count(cls, disk_count: int) -> int:
        """Ensure the requested number of disks falls within 1..10."""
        if not isinstance(disk_count, int) or isinstance(disk_count, bool):
            raise ValueError("Disk count must be a whole number.")
        if disk_count < cls.MIN_DISKS or disk_count > cls.MAX_DISKS:
            raise ValueError(
                f"Disk count must be between {cls.MIN_DISKS} and {cls.MAX_DISKS}."
            )
        return disk_count

    @property
    def disk_count(self) -> int:
        """Number of disks in the current game."""
        return self._disk_count

    @property
    def move_count(self) -> int:
        """Number of valid moves completed so far."""
        return self._move_count

    def minimum_moves(self) -> int:
        """Theoretical minimum moves to solve: (2^disk_count) - 1."""
        return (2 ** self._disk_count) - 1

    def get_peg_disks(self, peg_index: int) -> list[int]:
        """Return disk sizes on a peg from bottom (index 0) to top."""
        if peg_index < 0 or peg_index >= self.PEG_COUNT:
            raise ValueError(f"Invalid peg index: {peg_index}.")
        return self._pegs[peg_index].to_list()

    def can_move(self, source_peg: int, dest_peg: int) -> tuple[bool, str]:
        """Check whether moving the top disk from source_peg to dest_peg is legal."""
        if source_peg < 0 or source_peg >= self.PEG_COUNT:
            return False, "Invalid source peg."
        if dest_peg < 0 or dest_peg >= self.PEG_COUNT:
            return False, "Invalid destination peg."
        if source_peg == dest_peg:
            return False, "Choose a different destination peg."
        if self._pegs[source_peg].is_empty():
            return False, f"Peg {source_peg + 1} has no disks to move."

        moving_disk = self._pegs[source_peg].peek()
        if not self._pegs[dest_peg].is_empty():
            top_dest_disk = self._pegs[dest_peg].peek()
            if moving_disk > top_dest_disk:
                return (
                    False,
                    f"Illegal move: disk {moving_disk} cannot sit on smaller disk {top_dest_disk}.",
                )
        return True, "Valid move."

    def move_disk(self, source_peg: int, dest_peg: int) -> tuple[bool, str]:
        """Attempt to move one disk from source_peg to dest_peg."""
        allowed, message = self.can_move(source_peg, dest_peg)
        if not allowed:
            return False, message

        disk = self._pegs[source_peg].pop()
        self._pegs[dest_peg].push(disk)
        self._move_count += 1
        return True, f"Moved disk {disk} from Peg {source_peg + 1} to Peg {dest_peg + 1}."

    def is_won(self) -> bool:
        """Return True when every disk has reached Peg 3 (rightmost peg)."""
        return self._pegs[self.TARGET_PEG_INDEX].size() == self._disk_count

    def reset(self, disk_count: Optional[int] = None) -> None:
        """Reset all pegs to the starting tower and clear the move counter."""
        if disk_count is not None:
            self._disk_count = self._validate_disk_count(disk_count)

        for peg_stack in self._pegs:
            peg_stack.clear()

        # Push largest disk first so disk 1 (smallest) ends up on top of Peg 1.
        for disk_size in range(self._disk_count, 0, -1):
            self._pegs[self.START_PEG_INDEX].push(disk_size)

        self._move_count = 0


def generate_hanoi_solution(
    disk_count: int,
    source_peg: int = HanoiGame.START_PEG_INDEX,
    auxiliary_peg: int = 1,
    target_peg: int = HanoiGame.TARGET_PEG_INDEX,
) -> list[tuple[int, int]]:
    """Return the optimal sequence of (source_peg, dest_peg) moves for `disk_count`.

    Uses standard recursion: move `disk_count - 1` disks out of the way to the
    auxiliary peg, move the largest disk to the target peg, then move the
    `disk_count - 1` disks onto the target peg.
    """
    if disk_count < HanoiGame.MIN_DISKS or disk_count > HanoiGame.MAX_DISKS:
        raise ValueError(
            f"Disk count must be between {HanoiGame.MIN_DISKS} and {HanoiGame.MAX_DISKS}."
        )

    moves: list[tuple[int, int]] = []

    def solve_recursive(count: int, origin: int, spare: int, destination: int) -> None:
        if count == 0:
            return
        solve_recursive(count - 1, origin, destination, spare)
        moves.append((origin, destination))
        solve_recursive(count - 1, spare, origin, destination)

    solve_recursive(disk_count, source_peg, auxiliary_peg, target_peg)
    return moves
