# DSA Case Studies

An interactive desktop application in Python (`pygame` + `pygame_gui`) demonstrating five classic Data Structures & Algorithms case studies inside a single `1920x1080` window. All core data structures (stack, singly-linked queue, binary tree, binary search tree, and Towers of Hanoi) are implemented from scratch in plain Python modules with zero `pygame` imports.

---

## Setup & Installation

Requires **Python 3.11**.

```bash
py -3.11 -m pip install -r requirements.txt
```

### Generating Car Silhouettes (Optional)

Source black-on-white car PNGs live in `raw_cars/`. To regenerate the pure-white RGBA sprites in `assets/cars/` (tinted at runtime in code):

```bash
py -3.11 tools/make_silhouettes.py
```

---

## Running the App & Tests

Launch the application (double-click `run.bat` or run from a terminal):

```bash
py -3.11 main.py
```

Run the unit test suite:

```bash
py -3.11 -m pytest -v
```

---

## Project Structure

- `main.py` — Single `1920x1080` application window, main loop, and scene router.
- `logic/` — Pure Python DSA implementations (`stack.py`, `queue_.py`, `binary_tree.py`, `bst.py`, `hanoi.py`, `parking_types.py`) with no `pygame` imports.
- `ui/` — Shared light theme, `pygame_gui` helpers, `SpeedControl`, `LogPanel`, `CarSpriteBank`, and tree drawing helpers.
- `scenes/` — Main menu and the five interactive case study scenes.
- `tools/make_silhouettes.py` — Pillow converter from `raw_cars/` to `assets/cars/`.
- `tests/` — `pytest` unit tests covering stack, queue, binary tree, BST, and Towers of Hanoi logic.

---

## Case Study Summaries

### 1. Parking Lot — Stack (LIFO)
A 10-slot dead-end lane with a single entrance/exit gate modeled as a Last-In, First-Out stack (`logic/stack.py`, `scenes/parking_stack_scene.py`). Cars park sequentially from Slot 1 toward the gate, and clicking any parked car initiates its departure: every car parked on top of it pops out into a temporary holding area (logged as `EXIT — moved out to unblock`), the target car leaves permanently (logged as `EXIT — departed`), and the displaced cars re-enter in reverse pop order (logged as `ENTER — re-entered`). Pressing **Arrive** when all 10 slots are occupied displays a lot-full banner and records a `LOT FULL` entry in the live log, while **Auto Demo** runs a 10-car fill followed by departing Car #5 and Car #1.

### 2. Parking Lot — Queue (FIFO)
A 10-slot lane modeled as a First-In, First-Out singly-linked queue (`logic/queue_.py`, `scenes/parking_queue_scene.py`). New arrivals slide to the back-most free slot while Slot 1 sits at the exit gate; when the front car (Slot 1) departs, every car behind it shifts forward one slot without leaving the lot or generating extra log entries. When a car deeper in the queue departs, only the cars ahead of it exit temporarily, then re-enter at the front in their original order while cars behind the gap shift up—demonstrated automatically by **Auto Demo** (10 arrivals, Car #1 departs, then Car #4 departs).

### 3. Binary Tree (Infix Expression Tree)
An infix expression tree builder and animator supporting up to 31 nodes (`logic/binary_tree.py`, `scenes/binary_tree_scene.py`). Users type an infix expression containing single-letter or numeric operands, binary operators (`+`, `-`, `*`, `/`, `^` with `^` right-associative), and parentheses `()`, validated via a Shunting-Yard parser that rejects unary minus, unbalanced parentheses, adjacent operators/operands, and expressions over 31 nodes. During the **Build** animation (re-playable via **Replay Build**), nodes appear parent-before-child with edges growing from parent to child, while **In-order**, **Pre-order**, and **Post-order** buttons animate a visiting highlight using the core traversal sequences; **Load Sample** fills `A+B^C/D*E^F-G*H`.

### 4. Binary Search Tree (BST)
An integer Binary Search Tree builder and animator supporting up to 31 nodes (`logic/bst.py`, `scenes/bst_scene.py`). Users enter a node count and comma- or space-separated integers (including negatives); duplicates are allowed and placed into the right subtree (`value >= node.value`), highlighted in gold. During the **Build** animation (re-playable via **Replay Build**), each number highlights its comparison path from the root down to its insertion point while existing nodes slide smoothly to their auto-scaled `(in-order rank, depth)` positions, and **Animate In-order** steps through the sorted visiting sequence; **Load Sample** populates `50, 30, 70, 20, 40, 60, 80, 40`.

### 5. Towers of Hanoi
An interactive 3-peg puzzle using three hand-built `Stack` instances for 1 to 10 disks (`logic/hanoi.py`, `scenes/hanoi_scene.py`). Players set the disk count, click a source peg then a destination peg to move one disk at a time—enforcing the rule that no larger disk may sit on a smaller one—until the entire tower reaches Peg 3. A live move counter compares progress against the theoretical minimum $(2^n - 1)$, a **Speed** slider adjusts animation pace from Slow to Instant, and **Auto Solve** (with **Stop**) demonstrates the optimal recursive solution step-by-step.
