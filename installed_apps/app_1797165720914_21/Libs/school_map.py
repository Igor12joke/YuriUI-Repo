"""School 18x18 layout, code notes, key, batteries, medkits, and light switches."""

from __future__ import annotations

import random

# 0 = empty, 1 = school wall, 2 = classroom door frame, 3 = locked exit door
SCHOOL_GRID = [
    [1, 1, 1, 1, 1, 1, 1, 1, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1],
    [1, 1, 2, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 2, 1, 1, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 1, 2, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 2, 1, 1, 1],
    [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1],
    [1, 1, 1, 1, 1, 1, 0, 1, 2, 1, 0, 1, 1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 1, 2, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 2, 1, 1, 1],
    [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 1],
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
]

MAP_H = len(SCHOOL_GRID)
MAP_W = len(SCHOOL_GRID[0])
EXIT_POS = (8.5, 0.5)
PLAYER_START = (8.5, 13.0)
SAIKO_START = (2.5, 2.5)


def is_solid(x: float, y: float) -> bool:
    ix, iy = int(x), int(y)
    if ix < 0 or iy < 0 or ix >= MAP_W or iy >= MAP_H:
        return True
    return SCHOOL_GRID[iy][ix] in (1, 3)


def tile_at(ix: int, iy: int) -> int:
    if ix < 0 or iy < 0 or ix >= MAP_W or iy >= MAP_H:
        return 1
    return SCHOOL_GRID[iy][ix]


def create_round_items() -> tuple[str, list[dict]]:
    digits = [str(random.randint(0, 9)) for _ in range(4)]
    code_str = "".join(digits)
    items = [
        {"id": "note1", "kind": "note", "slot": 0, "digit": digits[0], "x": 2.5, "y": 2.2, "taken": False, "label": f"Code #1: {digits[0]}"},
        {"id": "note2", "kind": "note", "slot": 1, "digit": digits[1], "x": 14.5, "y": 2.2, "taken": False, "label": f"Code #2: {digits[1]}"},
        {"id": "note3", "kind": "note", "slot": 2, "digit": digits[2], "x": 2.5, "y": 9.5, "taken": False, "label": f"Code #3: {digits[2]}"},
        {"id": "note4", "kind": "note", "slot": 3, "digit": digits[3], "x": 14.5, "y": 9.5, "taken": False, "label": f"Code #4: {digits[3]}"},
        {"id": "key", "kind": "key", "x": 2.5, "y": 15.8, "taken": False, "label": "Exit Key"},
        {"id": "bat1", "kind": "battery", "x": 8.5, "y": 5.8, "taken": False, "label": "Battery"},
        {"id": "bat2", "kind": "battery", "x": 14.5, "y": 15.8, "taken": False, "label": "Battery"},
        {"id": "med1", "kind": "medkit", "x": 8.5, "y": 9.5, "taken": False, "label": "Medkit"},
        {"id": "sw1", "kind": "switch", "x": 6.2, "y": 5.5, "taken": False, "label": "Light Switch"},
        {"id": "sw2", "kind": "switch", "x": 11.8, "y": 12.5, "taken": False, "label": "Light Switch"},
    ]
    return code_str, items
