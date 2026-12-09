# DSA Case Studies: Antigravity Handoff Brief

Read this whole file before writing any code. Everything under **Confirmed** is decided and must not be changed. All open items have been resolved (see section 6). If anything is still unclear, **ask the group, never guess**.

---

## 1. Project summary

A Data Structures & Algorithms course project: **5 case studies** in one interactive desktop app.

- **Language:** Python 3
- **Graphics/input:** PyGame
- **UI widgets:** `pygame_gui` add-on (buttons, text boxes)
- **Packaging:** ONE app with a main menu to pick a case study
- **Window:** fixed **1920x1080** (the group records a 15-minute video presentation)
- **Build model:** agents write the code, the group reviews it

The grade is about showing stacks, queues and trees working. The group must be able to explain the code on camera, so **readability beats cleverness**.

---

## 2. Confirmed decisions

| Topic | Decision |
|---|---|
| Language | Python + PyGame |
| UI kit | `pygame_gui` |
| Structure | Single app, main menu → 5 case studies, back-to-menu from each |
| Window | Fixed 1920x1080 |
| Parking lot controls | An **Arrive** button adds the next car. **Clicking a parked car** makes it depart. |
| Case #3 input | **Level-order entry**; the user defines an **empty marker** that means "null slot" |
| Work split | Agents build everything; the group reviews |
| Theme | **Light, clean** color scheme, consistent across all scenes |
| Animation | Speed slider (slow → normal → instant) on all animated scenes |
| Cars | Side-view white silhouette PNGs supplied by the group, tinted in code |
| Parking log line | `time + car # + model + ENTER/EXIT + reason` |
| Parking lot full | Arrive shows a "Lot full" message and adds a note to the log |
| Hanoi disks | Player picks the number, **1 to 10 max** (1,023 moves at 10) |
| BST duplicates | Allowed; a duplicate goes in the **right subtree** |
| Binary Tree (#3) size | Drawing must support **up to 31 nodes** |

---

## 3. Architecture rules (important)

1. **Separate logic from drawing.** Core data-structure code lives in plain Python modules with **no pygame imports**, so the group can read and test it.
2. **Implement the data structures by hand.** Do NOT use `collections.deque`, `queue.Queue`, `heapq`, or a library tree. Build the stack, queue and tree nodes from scratch (a Python `list` as backing storage for the stack is acceptable if commented). The point of the course is to show the structure.
3. **Comment the DSA logic** in plain language: why the stack pops the blocking cars, why the queue shifts up, and so on.
4. **Small functions, clear names.** No one-letter variables in core logic.
5. **Add simple unit tests** for each core module (`pytest`), covering the examples in section 5.

### Suggested file layout

```
dsa_project/
├── main.py                  # entry point, menu, state switching
├── ui/
│   ├── theme.py             # colors, fonts, constants (1920x1080)
│   ├── widgets.py           # shared helpers on top of pygame_gui
│   └── log_panel.py         # live scrolling log panel
├── logic/
│   ├── stack.py
│   ├── queue_.py
│   ├── binary_tree.py
│   ├── bst.py
│   └── hanoi.py
├── scenes/
│   ├── menu_scene.py
│   ├── parking_stack_scene.py
│   ├── parking_queue_scene.py
│   ├── binary_tree_scene.py
│   ├── bst_scene.py
│   └── hanoi_scene.py
├── tests/
├── requirements.txt
└── README.md
```

---

## 4. Shared features

- **Main menu:** 5 buttons plus Quit.
- **Back button** on every scene.
- **LogPanel** (reused by both parking lots): shows entries live, auto-scrolls to newest, never overflows the panel.
- **Consistent look:** one theme file with a **light, clean** color scheme, readable at 1080p when screen-recorded (large fonts, high contrast). Because the background is light, the sprite tint color must be a **dark** color (e.g. charcoal or navy). Never draw the white source silhouettes untinted.

---

## 5. Case study specs

### Case Study #1: Parking Lot (Stack)

- 10 slots, **one opening** used for both entrance and exit.
- Cars are numbered ascending: car #1 takes slot 1, the next car slot 2, and so on.
- The lot behaves as a **stack**. When a car leaves, every car **on top of it** (parked after it) must exit first, then **re-enter** after the target car is out.
- Example: lot is full, car #1 leaves → cars #10 down to #2 exit, car #1 leaves, cars re-enter.
- **Documentation:** log every exit and every entrance of every vehicle. A car counts as exiting even if it only left temporarily to unblock another car. The log must be **shown and updated live**.
- **Log line format:** `time + car # + model + ENTER/EXIT + reason` (reason examples: "arrived", "departed", "moved out to unblock car 3", "re-entered").
- **Lot full:** if Arrive is pressed with all 10 slots taken, show a clear "Lot full" message on screen and add a note to the log. Do not add a car.
- Controls: **Arrive** button; **click a parked car** to make it depart.
- Animate cars moving through the single opening so the forced exit/re-enter is visible.

### Case Study #2: Parking Lot (Queue)

- Same lot (10 slots, one opening, same logging rules, same controls).
- Behaves as a **queue (FIFO)**:
  - If **car 1 leaves**, the others simply **shift up** to fill the space. No exit/re-enter, so no log entries for them.
  - If **car 4 leaves**, cars 1, 2, 3 must exit first, then re-enter after car 4 is out.
- Log counts every real exit/entrance, including the temporary ones, using the same line format and the same lot-full behavior as Case Study #1.

### Case Study #3: Binary Tree

- Input flow:
  1. User enters the **total number of nodes**.
  2. User defines the **empty-node marker** (the symbol that means "no node here").
  3. User enters the node names/values in **level-order**, using the empty marker for null slots. Values can be letters, numbers, or expressions/operators (treat as strings).
- Output: the tree **drawn visually** (circles and lines), plus these three traversals:
  - **In-order** (Left, Root, Right)
  - **Pre-order** (Root, Left, Right)
  - **Post-order** (Left, Right, Root)
- The drawing must support **up to 31 nodes** (5 levels) and stay readable at 1920x1080. Reject larger counts with a clear message.
- Validate input (count mismatch, marker misuse) and show clear error messages.

### Case Study #4: Binary Search Tree

- User enters how many nodes they want, then enters **numbers only**, exactly that many (e.g. 10 nodes → 10 numbers).
- Reject non-numbers and wrong counts.
- **Duplicates are allowed.** A number equal to an existing node goes in the **right subtree**.
- Output: tree **drawn visually** plus the **in-order** traversal.

### Case Study #5: Towers of Hanoi

- An **interactive, playable** version: the user moves the disks.
- Standard rules: 3 pegs, one disk at a time, never a larger disk on a smaller one.
- The player **chooses the number of disks before starting**, from **1 to 10**. Reject values outside that range.
- Show a move counter. Include a Reset button.
- Show a win state when all disks reach the target peg.

---

## 5.5 Visual & Animation Spec

**Confirmed**

- **Animation speed slider** on every animated scene (both parking lots and Hanoi).
  - Range: slow (for the video recording) → normal → **instant** (no animation, for fast testing).
  - Changing it mid-animation must not break anything.
  - The log must still update correctly at every speed, including instant.
- **Branded race/sports cars.** Parking lot cars must look like distinct, recognizable performance cars, not generic boxes. Use a mix such as: F1 car, Toyota Supra, Lamborghini, Ferrari, BMW, and similar (e.g. Porsche, McLaren, Nissan GT-R).
  - Each car has its own **silhouette**. All cars share **one theme color** (tinted in code), so the set looks consistent.
  - Each car shows its **car number** and **model name** as a text label.
  - Cars are assigned to arrivals by cycling through the model list.
  - Do **not** draw or generate official brand logos. Distinguish models by silhouette shape and the text label.
- **Car graphics are supplied by the group as PNG sprite files.** The agent must NOT draw or download its own car art.
  - Location: `assets/cars/` in the project root.
  - Format: **side-view, flat white silhouette** PNG with a **transparent background**, one file per car model, all facing the **same direction** (right).
  - **Tinting:** the game tints the white sprites in code (theme color by default, **red** for the departing car, **yellow** for cars forced out). Do not bake colors into the files.
  - **Silhouette tool:** write `tools/make_silhouettes.py` (Pillow). It takes any PNGs from a `raw_cars/` folder and outputs flat white silhouettes . **The group's input files are solid black silhouettes on a plain white background** (cropped from an AI-generated image). Convert them like this: compute alpha from brightness (`alpha = 255 - luminance`) so near-white becomes transparent and black becomes opaque, with smooth anti-aliased edges. White cutouts inside the car (windows, gaps around the wheels) must end up **transparent**. Output pixels are pure white (255,255,255) with that alpha. Also accept PNGs that already have an alpha channel into `assets/cars/`, so mismatched source art still ends up consistent.
  - Naming: lowercase model name, e.g. `f1.png`, `supra.png`, `lamborghini.png`, `ferrari.png`, `bmw.png`.
  - The code **scans `assets/cars/` at startup** and builds the model list from whatever PNGs it finds, so adding or removing a file needs no code change. The displayed model name comes from the filename.
  - Sprites are **scaled automatically** to fit a parking slot while keeping their aspect ratio.
  - **Fallback:** if a sprite is missing or fails to load, draw a plain colored rectangle with the car number and model name, and keep running. Never crash.
  - Until the group drops sprites in, the agent should generate **temporary placeholder rectangles** and say so in its summary.

**Proposed defaults (the group can change these)**

- Departing car is highlighted **red**. Cars forced out to unblock it are highlighted **yellow**.
- Each log entry appears the moment its animation starts.
- Arrive button and car clicks are disabled while an animation is running (not at instant speed).
- Layout at 1920x1080: the 10 slots form a **horizontal dead-end lane** with side-view cars nose-to-tail and the single gate at one end. Live log panel on the right, controls and speed slider along the bottom.

---

## 6. Open items

None. Everything the group needed to decide has been decided (see section 2 and the specs above). Do not invent new requirements. If a gap appears while building, stop and ask the group.

---

## 7. Workflow for the agents

1. Create the project skeleton and `requirements.txt` (`pygame`, `pygame-gui`, `pytest`).
2. Build the core `logic/` modules **first** with tests, and show them to the group.
3. Build shared UI (`theme`, `widgets`, `log_panel`) and the main menu.
4. Build scenes one at a time in this order: **Hanoi → Stack lot → Queue lot → BST → Binary Tree**.
5. After each scene, stop and give the group a short summary (what it does, where the key logic is) before continuing.
6. Finish with a `README.md`: how to install, run, and a one-paragraph explanation per case study.

## 8. Reviewer checklist (for the group)

- [ ] Can each member point to the line where the stack pops blocking cars?
- [ ] Can each member explain why the queue version shifts cars up instead of re-entering?
- [ ] Is core logic free of pygame imports?
- [ ] Do all tests pass?
- [ ] Is the log updated live, including forced exits/re-entries?
- [ ] Does every scene have a working Back button?
- [ ] Does it run cleanly at 1920x1080 and look readable when screen-recorded?

## 9. Definition of done

All 5 scenes work from the main menu, tests pass, README exists, and the group can demo each case study in a smooth run for the 15-minute video.