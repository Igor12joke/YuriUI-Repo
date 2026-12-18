"""Fast QPainter 3D raycaster with Assests/*.png textures, flashlight & Saiko sprites."""

from __future__ import annotations

import math
from pathlib import Path

from PyQt6.QtCore import QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPen, QRadialGradient

from school_map import MAP_H, MAP_W, SCHOOL_GRID, tile_at


class SchoolRaycaster:
    def __init__(self, assets_dir: str | Path):
        self.assets_dir = Path(assets_dir) if assets_dir else Path(".")
        self.tex_wall = self._load_img("wall_school.png", QColor(150, 158, 172))
        self.tex_door = self._load_img("wall_door.png", QColor(126, 84, 58))
        self.tex_exit = self._load_img("wall_exit.png", QColor(64, 96, 110))
        self.spr_calm = self._load_img("saiko_calm.png", QColor(70, 130, 240))
        self.spr_yandere = self._load_img("saiko_yandere.png", QColor(240, 45, 85))
        self.spr_stun = self._load_img("saiko_stun.png", QColor(140, 150, 175))

    def _load_img(self, fname: str, fallback: QColor) -> QImage:
        p = self.assets_dir / fname
        if p.is_file():
            img = QImage(str(p))
            if not img.isNull():
                return img
        img = QImage(64, 64, QImage.Format.Format_RGBA8888)
        img.fill(fallback)
        return img

    def render(
        self,
        painter: QPainter,
        w: int,
        h: int,
        px: float,
        py: float,
        ang: float,
        saiko,
        items: list[dict],
        flashlight_on: bool,
        lights_on: bool,
        blood_flash: float,
    ) -> None:
        half_h = h // 2
        # Ceiling & floor
        ceil_col = QColor(24, 28, 42) if lights_on else QColor(8, 10, 18)
        floor_col = QColor(36, 40, 56) if lights_on else QColor(12, 14, 22)
        painter.fillRect(0, 0, w, half_h, ceil_col)
        painter.fillRect(0, half_h, w, h - half_h, floor_col)

        fov = math.pi / 3.0
        num_rays = 150 if w < 650 else 210
        strip_w = max(1.0, w / num_rays)
        z_buf = [25.0] * num_rays

        for i in range(num_rays):
            cam_x = (i / num_rays) - 0.5
            ray_ang = ang + cam_x * fov
            cos_a = math.cos(ray_ang)
            sin_a = math.sin(ray_ang)
            if abs(cos_a) < 1e-6:
                cos_a = 1e-6
            if abs(sin_a) < 1e-6:
                sin_a = 1e-6

            map_x = int(px)
            map_y = int(py)
            delta_x = abs(1.0 / cos_a)
            delta_y = abs(1.0 / sin_a)

            if cos_a < 0:
                step_x = -1
                side_x = (px - map_x) * delta_x
            else:
                step_x = 1
                side_x = (map_x + 1.0 - px) * delta_x

            if sin_a < 0:
                step_y = -1
                side_y = (py - map_y) * delta_y
            else:
                step_y = 1
                side_y = (map_y + 1.0 - py) * delta_y

            hit_tile = 1
            side = 0
            for _ in range(36):
                if side_x < side_y:
                    side_x += delta_x
                    map_x += step_x
                    side = 0
                else:
                    side_y += delta_y
                    map_y += step_y
                    side = 1
                t = tile_at(map_x, map_y)
                if t != 0:
                    hit_tile = t
                    break

            raw_dist = (side_x - delta_x) if side == 0 else (side_y - delta_y)
            perp_dist = max(0.12, raw_dist * math.cos(ray_ang - ang))
            z_buf[i] = perp_dist

            wall_h = min(h * 2.2, h / perp_dist)
            top = half_h - wall_h * 0.5

            hit_pos = (py + raw_dist * sin_a) if side == 0 else (px + raw_dist * cos_a)
            hit_pos -= math.floor(hit_pos)
            tex = self.tex_exit if hit_tile == 3 else (self.tex_door if hit_tile == 2 else self.tex_wall)
            tx = max(0, min(tex.width() - 1, int(hit_pos * tex.width())))

            sx = i * strip_w
            painter.drawImage(
                QRectF(sx, top, strip_w + 0.6, wall_h),
                tex,
                QRectF(tx, 0, 1, tex.height()),
            )

            # Lighting & flashlight cone
            center_falloff = abs(cam_x) * 2.0
            base_dark = 0.22 if lights_on else 0.72
            if flashlight_on and center_falloff < 0.65:
                cone = max(0.0, 1.0 - center_falloff / 0.65)
                base_dark = max(0.05, base_dark - 0.55 * cone)
            fog = min(0.92, base_dark + perp_dist * (0.065 if lights_on else 0.11) + (0.14 if side == 1 else 0.0))
            if saiko.state == "YANDERE" and not lights_on:
                painter.fillRect(QRectF(sx, top, strip_w + 0.6, wall_h), QColor(36, 4, 14, int(fog * 255)))
            else:
                painter.fillRect(QRectF(sx, top, strip_w + 0.6, wall_h), QColor(4, 7, 15, int(fog * 255)))

        # Draw collectible items
        for it in items:
            if it.get("taken"):
                continue
            self._draw_item_sprite(painter, w, h, px, py, ang, fov, num_rays, strip_w, z_buf, it)

        # Draw Saiko sprite with per-strip z-buffer occlusion
        spr = self.spr_yandere if saiko.state == "YANDERE" else (self.spr_stun if saiko.state == "STUNNED" else self.spr_calm)
        self._draw_billboard(
            painter, w, h, px, py, ang, fov, num_rays, strip_w, z_buf,
            saiko.x, saiko.y, spr, scale=0.92, y_shift=0.05
        )

        # Darkness / flashlight radial vignette
        if not lights_on:
            grad = QRadialGradient(w * 0.5, h * 0.5, max(w, h) * (0.52 if flashlight_on else 0.28))
            grad.setColorAt(0.0, QColor(0, 0, 0, 10 if flashlight_on else 135))
            grad.setColorAt(1.0, QColor(2, 4, 10, 215 if flashlight_on else 242))
            painter.fillRect(0, 0, w, h, grad)

        if blood_flash > 0.01:
            painter.fillRect(0, 0, w, h, QColor(190, 12, 34, int(min(1.0, blood_flash) * 155)))

        # Compact minimap top-right
        self._draw_minimap(painter, w, px, py, saiko, items)

    def _draw_item_sprite(self, painter, w, h, px, py, ang, fov, num_rays, strip_w, z_buf, it):
        dx = it["x"] - px
        dy = it["y"] - py
        dist = math.hypot(dx, dy)
        if dist < 0.2 or dist > 14.0:
            return
        rel = math.atan2(dy, dx) - ang
        while rel > math.pi:
            rel -= 2 * math.pi
        while rel < -math.pi:
            rel += 2 * math.pi
        if abs(rel) > fov * 0.65:
            return
        ray_idx = int((rel / fov + 0.5) * num_rays)
        if 0 <= ray_idx < num_rays and dist > z_buf[ray_idx]:
            return
        sx = (rel / fov + 0.5) * w
        sz = max(10.0, min(68.0, (h * 0.28) / max(0.35, dist)))
        sy = h * 0.5 + (h * 0.18) / max(0.4, dist)
        colors = {
            "note": QColor(245, 226, 120),
            "key": QColor(56, 226, 199),
            "battery": QColor(96, 165, 250),
            "medkit": QColor(244, 63, 94),
            "switch": QColor(251, 191, 36),
        }
        col = colors.get(it["kind"], QColor(255, 255, 255))
        painter.setPen(QPen(QColor(15, 20, 32), 2))
        painter.setBrush(col)
        painter.drawRoundedRect(QRectF(sx - sz * 0.5, sy - sz * 0.5, sz, sz), 5, 5)

    def _draw_billboard(self, painter, w, h, px, py, ang, fov, num_rays, strip_w, z_buf, sx_pos, sy_pos, img: QImage, scale=0.9, y_shift=0.0):
        dx = sx_pos - px
        dy = sy_pos - py
        dist = math.hypot(dx, dy)
        if dist < 0.25 or dist > 18.0:
            return
        rel = math.atan2(dy, dx) - ang
        while rel > math.pi:
            rel -= 2 * math.pi
        while rel < -math.pi:
            rel += 2 * math.pi
        if abs(rel) > fov * 0.72:
            return
        perp = max(0.25, dist * math.cos(rel))
        spr_h = min(h * 1.4, (h * scale) / perp)
        spr_w = spr_h * (img.width() / max(1, img.height()))
        cx = (rel / fov + 0.5) * w
        left = cx - spr_w * 0.5
        top = h * 0.5 - spr_h * (0.5 - y_shift)

        slices = 18
        sw_screen = spr_w / slices
        sw_tex = img.width() / slices
        for k in range(slices):
            px_mid = left + (k + 0.5) * sw_screen
            r_idx = int(px_mid / strip_w)
            if 0 <= r_idx < num_rays and perp < z_buf[r_idx]:
                painter.drawImage(
                    QRectF(left + k * sw_screen, top, sw_screen + 0.6, spr_h),
                    img,
                    QRectF(k * sw_tex, 0, sw_tex, img.height()),
                )

    def _draw_minimap(self, painter: QPainter, w: int, px: float, py: float, saiko, items: list[dict]):
        cell = 5
        mw = MAP_W * cell
        mh = MAP_H * cell
        ox = w - mw - 12
        oy = 54
        painter.fillRect(ox - 4, oy - 4, mw + 8, mh + 8, QColor(10, 14, 24, 185))
        for ry in range(MAP_H):
            for rx in range(MAP_W):
                t = SCHOOL_GRID[ry][rx]
                if t == 1:
                    painter.fillRect(ox + rx * cell, oy + ry * cell, cell, cell, QColor(110, 125, 155, 210))
                elif t == 2:
                    painter.fillRect(ox + rx * cell, oy + ry * cell, cell, cell, QColor(170, 115, 78, 210))
                elif t == 3:
                    painter.fillRect(ox + rx * cell, oy + ry * cell, cell, cell, QColor(56, 226, 199, 240))
        for it in items:
            if not it.get("taken") and it["kind"] in ("note", "key"):
                painter.fillRect(int(ox + it["x"] * cell - 1), int(oy + it["y"] * cell - 1), 3, 3, QColor(250, 204, 21))
        # Saiko dot
        s_col = QColor(255, 46, 85) if saiko.state == "YANDERE" else QColor(96, 165, 250)
        painter.fillRect(int(ox + saiko.x * cell - 2), int(oy + saiko.y * cell - 2), 4, 4, s_col)
        # Player dot
        painter.fillRect(int(ox + px * cell - 2), int(oy + py * cell - 2), 4, 4, QColor(56, 226, 199))
