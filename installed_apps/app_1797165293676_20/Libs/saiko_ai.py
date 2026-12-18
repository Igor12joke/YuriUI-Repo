"""Two-phase Saiko AI (Stalk / Yangire / Yandere Chase / Stunned) + Beat-for-Beat QTE."""

from __future__ import annotations

import math
import random

from school_map import is_solid


def has_line_of_sight(x0: float, y0: float, x1: float, y1: float) -> bool:
    dx = x1 - x0
    dy = y1 - y0
    dist = math.hypot(dx, dy)
    steps = max(2, int(dist * 6))
    for i in range(1, steps):
        t = i / steps
        if is_solid(x0 + dx * t, y0 + dy * t):
            return False
    return True


class SaikoAI:
    def __init__(self, start_x: float, start_y: float):
        self.x = start_x
        self.y = start_y
        self.state = "STALK"  # STALK, YANDERE, STUNNED
        self.phase_timer = 10.0
        self.stun_timer = 0.0
        self.attack_cd = 0.0
        self.light_sabotage_cd = 14.0
        self.whisper = "Senpai... where are you?"
        self.qte_active = False
        self.qte_key = "Q"
        self.qte_timer = 0.0
        self._wp_x = start_x
        self._wp_y = start_y
        self._wp_timer = 0.0

    def reset(self, start_x: float, start_y: float) -> None:
        self.__init__(start_x, start_y)

    def _move_towards(self, tx: float, ty: float, speed: float, dt: float) -> None:
        dx = tx - self.x
        dy = ty - self.y
        d = math.hypot(dx, dy)
        if d < 0.05:
            return
        ux, uy = dx / d, dy / d
        step = speed * dt
        nx = self.x + ux * step
        ny = self.y + uy * step
        if not is_solid(nx, self.y):
            self.x = nx
        if not is_solid(self.x, ny):
            self.y = ny
        # Corner slide assist
        if is_solid(nx, self.y) and is_solid(self.x, ny):
            alt_x = self.x + (-uy) * step
            alt_y = self.y + ux * step
            if not is_solid(alt_x, self.y):
                self.x = alt_x
            elif not is_solid(self.x, alt_y):
                self.y = alt_y

    def step(
        self,
        dt: float,
        px: float,
        py: float,
        flashlight_on: bool,
        school_lights_on: bool,
        sfx,
    ) -> dict:
        events = {"hit_player": 0, "lights_off": False, "qte_started": False, "qte_failed": False}

        if self.attack_cd > 0:
            self.attack_cd = max(0.0, self.attack_cd - dt)

        # Active QTE parry countdown
        if self.qte_active:
            self.qte_timer -= dt
            if self.qte_timer <= 0:
                self.qte_active = False
                events["qte_failed"] = True
                events["hit_player"] = 34
                self.attack_cd = 1.6
                self.whisper = "Caught you, Senpai!"
                sfx.play("hit")
            return events

        if self.state == "STUNNED":
            self.stun_timer -= dt
            if self.stun_timer <= 0:
                self.state = "YANDERE"
                self.phase_timer = 11.0
                self.whisper = "That hurt... now run!"
                sfx.play("laugh")
            return events

        dist = math.hypot(px - self.x, py - self.y)
        sees = has_line_of_sight(self.x, self.y, px, py)

        # Periodic light sabotage
        self.light_sabotage_cd -= dt
        if school_lights_on and self.light_sabotage_cd <= 0:
            self.light_sabotage_cd = random.uniform(16.0, 24.0)
            events["lights_off"] = True
            self.whisper = "Lights out... play with me!"
            sfx.play("laugh")

        self.phase_timer -= dt
        if self.state == "STALK":
            if (sees and dist < 5.5 and not flashlight_on) or self.phase_timer <= 0:
                self.state = "YANDERE"
                self.phase_timer = random.uniform(9.0, 14.0)
                self.whisper = "Found you! Don't run!"
                sfx.play("laugh")
        elif self.state == "YANDERE":
            if self.phase_timer <= 0 and dist > 5.0:
                self.state = "STALK"
                self.phase_timer = random.uniform(8.0, 12.0)
                self.whisper = "I can still hear you..."

        # Movement
        if self.state == "YANDERE":
            spd = 2.65 if sees else 2.05
            self._move_towards(px, py, spd, dt)
        else:
            if sees and dist > 3.6:
                self._move_towards(px, py, 1.35, dt)
            else:
                self._wp_timer -= dt
                if self._wp_timer <= 0 or math.hypot(self._wp_x - self.x, self._wp_y - self.y) < 0.6:
                    self._wp_timer = 3.5
                    self._wp_x = px + random.uniform(-4.5, 4.5)
                    self._wp_y = py + random.uniform(-4.5, 4.5)
                self._move_towards(self._wp_x, self._wp_y, 1.25, dt)

        # Attack trigger -> QTE parry window
        if dist < 1.15 and self.attack_cd <= 0 and self.state != "STUNNED":
            self.qte_active = True
            self.qte_key = random.choice(["Q", "E"])
            self.qte_timer = 0.80
            self.whisper = f"PARRY [{self.qte_key}]!"
            events["qte_started"] = True

        return events

    def try_parry(self, pressed_key: str, px: float, py: float, sfx) -> str:
        if not self.qte_active:
            return "none"
        self.qte_active = False
        if pressed_key.upper() == self.qte_key:
            self.state = "STUNNED"
            self.stun_timer = 3.8
            self.attack_cd = 2.0
            # Push Saiko back safely
            dx, dy = self.x - px, self.y - py
            d = max(0.01, math.hypot(dx, dy))
            push_x = self.x + (dx / d) * 1.4
            push_y = self.y + (dy / d) * 1.4
            if not is_solid(push_x, self.y):
                self.x = push_x
            if not is_solid(self.x, push_y):
                self.y = push_y
            self.whisper = "Ugh... no fair, Senpai!"
            sfx.play("parry")
            return "parried"
        self.attack_cd = 1.4
        self.whisper = "Wrong button!"
        sfx.play("hit")
        return "missed"
