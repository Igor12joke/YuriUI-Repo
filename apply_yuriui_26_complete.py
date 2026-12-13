#!/usr/bin/env python3
"""
YuriUI 26.0 Complete Liquid Glass Redesign
- Restores from main.py.bak_442 if present (idempotent)
- Upgrades ALL views & modes (Mobile, Tablet, PC, XMB, Settings, Wallet, YuriStore)
- Removes 2010 opaque panel_bg QSS that was hiding the glass backdrop
- Adds LiquidGlassPanel & LiquidGlassButton across Taskbar, Start Menu, Window Bars,
  Settings (main Back button + subpage Back buttons + sleek glass rows), Wallet, Store,
  plus slim 6px pill scrollbars and glass inputs.
- Does NOT push to git.
"""

import os
import py_compile
import shutil
import re
import sys

TARGET = os.path.expanduser("~/YuriUI_Development/yuriui-suite/yuriui/main.py")
if len(sys.argv) > 1:
    TARGET = os.path.expanduser(sys.argv[1])

if not os.path.exists(TARGET):
    raise SystemExit(f"main.py not found at: {TARGET}")

backup = TARGET + ".bak_442"
if os.path.exists(backup):
    shutil.copy2(backup, TARGET)
    print("Restored clean 4.4.2 base from backup.")
else:
    shutil.copy2(TARGET, backup)
    print("Backup created:", backup)

src = open(TARGET, encoding="utf-8").read()

# 1. Version bump
assert 'YURIUI_VERSION = "4.4.2"' in src, "Expected YURIUI_VERSION = 4.4.2"
src = src.replace('YURIUI_VERSION = "4.4.2"', 'YURIUI_VERSION = "26.0"', 1)

# 2. Creamy multi-pass WallpaperCanvas blur
old_blur = '''    def get_blurred_wallpaper(self) -> QPixmap:
        w, h = max(1, self.width()), max(1, self.height())
        if getattr(self, "_blur_cache", None) is not None and self._blur_cache.size() == QSize(w, h):
            return self._blur_cache
        pm = QPixmap(w, h)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        self._paint_bg(p, w, h)
        p.end()
        mid = pm.scaled(max(1, w // 6), max(1, h // 6), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        small = mid.scaled(max(1, w // 20), max(1, h // 20), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        mid2 = small.scaled(max(1, w // 5), max(1, h // 5), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self._blur_cache = mid2.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        return self._blur_cache'''

new_blur = '''    def get_blurred_wallpaper(self) -> QPixmap:
        w, h = max(1, self.width()), max(1, self.height())
        if getattr(self, "_blur_cache", None) is not None and self._blur_cache.size() == QSize(w, h):
            return self._blur_cache
        pm = QPixmap(w, h)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        self._paint_bg(p, w, h)
        p.end()
        s1 = pm.scaled(max(1, w // 3), max(1, h // 3), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        s2 = s1.scaled(max(1, w // 10), max(1, h // 10), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        s3 = s2.scaled(max(1, w // 4), max(1, h // 4), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self._blur_cache = s3.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        return self._blur_cache'''

assert old_blur in src, "get_blurred_wallpaper block not found"
src = src.replace(old_blur, new_blur, 1)

# 3. Inject LiquidGlassPanel, LiquidGlassButton, and upgraded Glass Widgets
start_marker = "class BlurredDock(QFrame):"
end_marker = "class BatteryHandle(QLabel):"
i0 = src.index(start_marker)
i1 = src.index(end_marker)

new_glass_block = '''def _find_wallpaper_canvas(widget: QWidget):
    win = widget.window()
    if win is not None:
        c = win.findChild(WallpaperCanvas)
        if c is not None:
            return c
    return None


def _draw_refracted_backdrop(p: QPainter, widget: QWidget, canvas: WallpaperCanvas, w: int, h: int, inset: int = 3):
    """Draws real optical-refraction blurred backdrop under any glass surface."""
    if canvas is None:
        return
    blur_pm = canvas.get_blurred_wallpaper()
    if blur_pm.isNull():
        return
    origin = widget.mapTo(canvas, QPoint(0, 0))
    pad = max(2, inset)
    src_rect = QRect(origin.x() + pad, origin.y() + pad, max(1, w - pad * 2), max(1, h - pad * 2))
    p.drawPixmap(QRect(0, 0, w, h), blur_pm, src_rect)


class LiquidGlassPanel(QFrame):
    """Universal Real Liquid Glass container (taskbar, start menu, views, window bars)."""

    def __init__(self, parent=None, radius: float = 18.0, tint_dark=(14, 20, 38, 128), top_only: bool = False):
        super().__init__(parent)
        self.radius = float(radius)
        self.tint_dark = tint_dark
        self.top_only = top_only
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("LiquidGlassPanel { background: transparent; border: none; }")

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 6 or h < 6:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        rect_f = QRectF(0.6, 0.6, w - 1.2, h - 1.2)
        path = QPainterPath()
        if self.top_only or self.radius <= 0.5:
            path.addRect(QRectF(0, 0, w, h))
        else:
            r = min(self.radius, rect_f.width() / 2.0, rect_f.height() / 2.0)
            path.addRoundedRect(rect_f, r, r)

        p.save()
        p.setClipPath(path)
        canvas = _find_wallpaper_canvas(self)
        _draw_refracted_backdrop(p, self, canvas, w, h, inset=4)

        tr, tg, tb, ta = self.tint_dark
        if canvas is not None and not canvas.dark and ta < 200:
            p.fillRect(self.rect(), QColor(232, 238, 250, min(225, max(165, ta + 20))))
        else:
            p.fillRect(self.rect(), QColor(tr, tg, tb, ta))

        hl = QLinearGradient(0, 0, 0, h)
        hl.setColorAt(0.0, QColor(255, 255, 255, 68))
        hl.setColorAt(0.18, QColor(255, 255, 255, 22))
        hl.setColorAt(0.72, QColor(120, 210, 255, 10))
        hl.setColorAt(1.0, QColor(56, 226, 199, 26))
        p.fillRect(self.rect(), hl)
        p.restore()

        if self.top_only:
            p.setPen(QPen(QColor(255, 255, 255, 145), 1.2))
            p.drawLine(0, 1, w, 1)
        elif self.radius > 0.5:
            rim = QLinearGradient(0, 0, w, h)
            rim.setColorAt(0.0, QColor(255, 255, 255, 175))
            rim.setColorAt(0.45, QColor(175, 235, 255, 68))
            rim.setColorAt(1.0, QColor(56, 226, 199, 125))
            p.setPen(QPen(QBrush(rim), 1.25))
            p.drawPath(path)
        p.end()


class LiquidGlassButton(QPushButton):
    """Modern Liquid Glass pill/tile button with live refraction & cursor-following specular glow."""

    def __init__(self, text="", parent=None, radius: float = 14.0, accent: str = "glass"):
        super().__init__(text, parent)
        self.radius = float(radius)
        self.accent = accent
        self._hovered = False
        self._pressed = False
        self._hover_pos = None
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("QPushButton { background: transparent; border: none; color: #f8fafc; font-weight: 600; padding: 0 12px; }")

    def enterEvent(self, event):
        self._hovered = True
        self._hover_pos = event.position()
        self.update()
        super().enterEvent(event)

    def mouseMoveEvent(self, event):
        self._hover_pos = event.position()
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._pressed = False
        self._hover_pos = None
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        self._pressed = True
        self._hover_pos = event.position()
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 6 or h < 6:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        rect_f = QRectF(0.8, 0.8, w - 1.6, h - 1.6)
        r = min(self.radius, rect_f.width() / 2.0, rect_f.height() / 2.0)
        path = QPainterPath()
        path.addRoundedRect(rect_f, r, r)

        p.save()
        p.setClipPath(path)

        canvas = _find_wallpaper_canvas(self)
        if self.accent == "glass":
            _draw_refracted_backdrop(p, self, canvas, w, h, inset=2)

        boost = 26 if self._hovered else 0
        if self._pressed:
            boost = -14

        if self.accent == "danger":
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0.0, QColor(244, 63, 94, max(0, min(255, 225 + boost))))
            g.setColorAt(1.0, QColor(190, 18, 60, max(0, min(255, 225 + boost))))
            p.fillRect(self.rect(), g)
        elif self.accent == "teal":
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0.0, QColor(56, 226, 199, max(0, min(255, 215 + boost))))
            g.setColorAt(1.0, QColor(18, 165, 142, max(0, min(255, 215 + boost))))
            p.fillRect(self.rect(), g)
        elif self.accent == "blue":
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0.0, QColor(96, 130, 255, max(0, min(255, 225 + boost))))
            g.setColorAt(1.0, QColor(59, 88, 225, max(0, min(255, 225 + boost))))
            p.fillRect(self.rect(), g)
        else:
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0.0, QColor(255, 255, 255, max(0, min(255, 82 + boost))))
            g.setColorAt(0.28, QColor(255, 255, 255, max(0, min(255, 36 + boost))))
            g.setColorAt(1.0, QColor(160, 215, 255, max(0, min(255, 34 + boost))))
            p.fillRect(self.rect(), g)

        if self._hovered and self._hover_pos is not None:
            rg = QRadialGradient(self._hover_pos, max(w, h) * 0.72)
            rg.setColorAt(0.0, QColor(255, 255, 255, 95))
            rg.setColorAt(0.5, QColor(160, 235, 255, 30))
            rg.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(self.rect(), rg)
        p.restore()

        rim = QLinearGradient(0, 0, w, h)
        rim.setColorAt(0.0, QColor(255, 255, 255, 185 if self._hovered else 145))
        rim.setColorAt(0.5, QColor(175, 235, 255, 65))
        rim.setColorAt(1.0, QColor(56, 226, 199, 135 if self._hovered else 95))
        p.setPen(QPen(QBrush(rim), 1.2))
        p.drawPath(path)

        ic = self.icon()
        txt = self.text()
        if not ic.isNull() and not txt:
            sz = self.iconSize()
            ic.paint(p, (w - sz.width()) // 2, (h - sz.height()) // 2, sz.width(), sz.height())
        elif txt:
            p.setPen(QColor("#071514") if self.accent == "teal" else QColor("#f8fafc"))
            p.setFont(self.font())
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, txt)
        p.end()


class BlurredDock(QFrame):
    def __init__(self, canvas: WallpaperCanvas, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        self.glass_mode = "liquid"
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def set_glass_mode(self, mode: str):
        self.glass_mode = mode if mode in ("liquid", "frozen", "soft") else "liquid"
        self.update()

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 6 or h < 6:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r_rect = QRectF(0.8, 0.8, w - 1.6, h - 1.6)
        path = QPainterPath()
        path.addRoundedRect(r_rect, 28.0, 28.0)

        p.save()
        p.setClipPath(path)
        _draw_refracted_backdrop(p, self, self.canvas, w, h, inset=4)

        gm = self.glass_mode
        if gm == "liquid":
            base_c = QColor(14, 20, 38, 62) if self.canvas.dark else QColor(255, 255, 255, 38)
            p.fillRect(self.rect(), base_c)
            hl = QLinearGradient(0, 0, 0, h)
            hl.setColorAt(0.0, QColor(255, 255, 255, 148))
            hl.setColorAt(0.14, QColor(255, 255, 255, 48))
            hl.setColorAt(0.52, QColor(145, 225, 255, 14))
            hl.setColorAt(0.86, QColor(56, 226, 199, 32))
            hl.setColorAt(1.0, QColor(255, 255, 255, 76))
            p.fillRect(self.rect(), hl)

            sheen = QLinearGradient(0, 0, w * 0.7, h)
            sheen.setColorAt(0.0, QColor(255, 255, 255, 58))
            sheen.setColorAt(0.42, QColor(255, 255, 255, 10))
            sheen.setColorAt(1.0, QColor(120, 220, 255, 20))
            p.fillRect(self.rect(), sheen)

            p.setPen(QPen(QColor(255, 255, 255, 72), 3.6))
            p.drawRoundedRect(r_rect.adjusted(2.2, 2.2, -2.2, -2.2), 26.0, 26.0)
            rim_grad = QLinearGradient(0, 0, w, h)
            rim_grad.setColorAt(0.0, QColor(255, 255, 255, 215))
            rim_grad.setColorAt(0.35, QColor(175, 240, 255, 115))
            rim_grad.setColorAt(0.75, QColor(56, 226, 199, 130))
            rim_grad.setColorAt(1.0, QColor(255, 255, 255, 175))
            p.restore()
            p.setPen(QPen(QColor(115, 220, 255, 65), 3.5))
            p.drawRoundedRect(r_rect.adjusted(1.5, 1.5, -1.5, -1.5), 27.0, 27.0)
            p.setPen(QPen(QBrush(rim_grad), 1.45))
            p.drawRoundedRect(r_rect, 28.0, 28.0)
            return
        elif gm == "frozen":
            base_c = QColor(20, 32, 54, 134) if self.canvas.dark else QColor(220, 236, 255, 104)
            p.fillRect(self.rect(), base_c)
            rim_color = QColor(218, 240, 255, 165)
            glow_color = QColor(160, 215, 255, 55)
        else:
            base_c = QColor(24, 26, 36, 122) if self.canvas.dark else QColor(255, 255, 255, 78)
            p.fillRect(self.rect(), base_c)
            rim_color = QColor(255, 255, 255, 86)
            glow_color = QColor(255, 255, 255, 26)

        p.restore()
        p.setPen(QPen(glow_color, 3.0))
        p.drawRoundedRect(r_rect.adjusted(1.5, 1.5, -1.5, -1.5), 27.0, 27.0)
        p.setPen(QPen(rim_color, 1.4))
        p.drawRoundedRect(r_rect, 28.0, 28.0)


class BlurredControlCenter(QWidget):
    """Шторка и центр сообщений с Real Liquid Glass + Highlights & Glow."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bg_pixmap = None
        self.glass_mode = "liquid"

    def set_glass_mode(self, mode: str):
        self.glass_mode = mode if mode in ("liquid", "frozen", "soft") else "liquid"
        self.update()

    def set_blur_snapshot(self, pixmap: QPixmap):
        w, h = pixmap.width(), pixmap.height()
        div = 11 if self.glass_mode == "liquid" else (24 if self.glass_mode == "frozen" else 18)
        s1 = pixmap.scaled(max(1, w // 3), max(1, h // 3), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        s2 = s1.scaled(max(1, w // div), max(1, h // div), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        s3 = s2.scaled(max(1, w // 4), max(1, h // 4), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.bg_pixmap = s3.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.bg_pixmap:
            p.drawPixmap(0, 0, self.bg_pixmap)
        gm = self.glass_mode
        if gm == "liquid":
            p.fillRect(self.rect(), QColor(12, 18, 34, 86))
            glow = QLinearGradient(0, 0, 0, self.height())
            glow.setColorAt(0.0, QColor(180, 238, 255, 62))
            glow.setColorAt(0.22, QColor(255, 255, 255, 20))
            glow.setColorAt(0.70, QColor(76, 102, 245, 16))
            glow.setColorAt(1.0, QColor(56, 226, 199, 38))
            p.fillRect(self.rect(), glow)
        elif gm == "frozen":
            p.fillRect(self.rect(), QColor(18, 28, 46, 148))
            frost = QLinearGradient(0, 0, self.width(), self.height())
            frost.setColorAt(0.0, QColor(215, 238, 255, 36))
            frost.setColorAt(1.0, QColor(165, 205, 255, 18))
            p.fillRect(self.rect(), frost)
        else:
            p.fillRect(self.rect(), QColor(26, 26, 34, 138))


class GlassTileButton(QPushButton):
    """Плитка Real Liquid Glass с живым преломлением фона и перетекающим бликом за курсором."""

    def __init__(self, text="", parent=None, radius=22.0):
        super().__init__(text, parent)
        self.glass_mode = "liquid"
        self.tone = "off"
        self.radius = float(radius)
        self._hovered = False
        self._pressed = False
        self._hover_pos = None
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("QPushButton { background: transparent; border: none; padding: 0px; }")

    def set_glass_style(self, mode: str, tone: str = "off"):
        self.glass_mode = mode if mode in ("liquid", "frozen", "soft") else "liquid"
        self.tone = tone
        self.update()

    def enterEvent(self, event):
        self._hovered = True
        self._hover_pos = event.position()
        self.update()
        super().enterEvent(event)

    def mouseMoveEvent(self, event):
        self._hover_pos = event.position()
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._pressed = False
        self._hover_pos = None
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        self._pressed = True
        self._hover_pos = event.position()
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 6 or h < 6:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        rect_f = QRectF(0.9, 0.9, w - 1.8, h - 1.8)
        r = min(self.radius, rect_f.width() / 2.0, rect_f.height() / 2.0)
        path = QPainterPath()
        path.addRoundedRect(rect_f, r, r)

        p.save()
        p.setClipPath(path)

        gm = self.glass_mode
        tone = self.tone
        boost = 20 if self._hovered else 0
        if self._pressed:
            boost = -10

        if gm == "liquid" and tone == "off":
            canvas = _find_wallpaper_canvas(self)
            _draw_refracted_backdrop(p, self, canvas, w, h, inset=3)

        def _clamp(val):
            return max(0, min(255, val))

        if gm == "liquid":
            grad = QLinearGradient(0, 0, 0, h)
            if tone == "on":
                grad.setColorAt(0.0, QColor(148, 174, 255, _clamp(235 + boost)))
                grad.setColorAt(0.22, QColor(92, 118, 248, _clamp(224 + boost)))
                grad.setColorAt(0.70, QColor(68, 92, 232, _clamp(220 + boost)))
                grad.setColorAt(1.0, QColor(50, 74, 212, _clamp(234 + boost)))
            elif tone == "teal":
                grad.setColorAt(0.0, QColor(128, 250, 232, _clamp(235 + boost)))
                grad.setColorAt(0.22, QColor(38, 205, 178, _clamp(224 + boost)))
                grad.setColorAt(0.70, QColor(22, 180, 155, _clamp(220 + boost)))
                grad.setColorAt(1.0, QColor(14, 150, 130, _clamp(234 + boost)))
            elif tone == "recents_on":
                grad.setColorAt(0.0, QColor(56, 226, 199, _clamp(112 + boost)))
                grad.setColorAt(1.0, QColor(24, 191, 165, _clamp(64 + boost)))
            else:
                grad.setColorAt(0.0, QColor(255, 255, 255, _clamp(88 + boost)))
                grad.setColorAt(0.20, QColor(255, 255, 255, _clamp(34 + boost)))
                grad.setColorAt(0.72, QColor(180, 225, 255, _clamp(18 + boost)))
                grad.setColorAt(1.0, QColor(255, 255, 255, _clamp(54 + boost)))
            p.fillRect(self.rect(), grad)

            if self._hovered and self._hover_pos is not None:
                rad_g = QRadialGradient(self._hover_pos, max(w, h) * 0.65)
                rad_g.setColorAt(0.0, QColor(255, 255, 255, 92))
                rad_g.setColorAt(0.45, QColor(160, 235, 255, 28))
                rad_g.setColorAt(1.0, QColor(255, 255, 255, 0))
                p.fillRect(self.rect(), rad_g)

            sheen = QLinearGradient(0, 0, w * 0.72, h * 0.65)
            sheen.setColorAt(0.0, QColor(255, 255, 255, 48 if tone != "off" else 40))
            sheen.setColorAt(0.45, QColor(255, 255, 255, 8))
            sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(self.rect(), sheen)
        elif gm == "frozen":
            grad = QLinearGradient(0, 0, w, h)
            if tone == "on":
                grad.setColorAt(0.0, QColor(96, 126, 255, _clamp(226 + boost)))
                grad.setColorAt(1.0, QColor(64, 88, 218, _clamp(222 + boost)))
            elif tone == "teal":
                grad.setColorAt(0.0, QColor(48, 215, 190, _clamp(226 + boost)))
                grad.setColorAt(1.0, QColor(18, 165, 142, _clamp(222 + boost)))
            elif tone == "recents_on":
                grad.setColorAt(0.0, QColor(56, 226, 199, _clamp(96 + boost)))
                grad.setColorAt(1.0, QColor(24, 191, 165, _clamp(58 + boost)))
            else:
                grad.setColorAt(0.0, QColor(215, 236, 255, _clamp(74 + boost)))
                grad.setColorAt(1.0, QColor(180, 214, 255, _clamp(42 + boost)))
            p.fillRect(self.rect(), grad)
        else:
            if tone == "on":
                bg = QColor(76, 102, 245, _clamp(214 + boost))
            elif tone == "teal":
                bg = QColor(24, 191, 165, _clamp(214 + boost))
            elif tone == "recents_on":
                bg = QColor(36, 198, 174, _clamp(96 + boost))
            else:
                bg = QColor(255, 255, 255, _clamp(46 + boost))
            p.fillRect(self.rect(), bg)

        p.restore()

        if gm == "liquid":
            if tone == "recents_on":
                p.setPen(QPen(QColor(56, 226, 199, 64), 2.4))
                p.drawPath(path)
                rim_grad = QLinearGradient(0, 0, w, h)
                rim_grad.setColorAt(0.0, QColor(175, 255, 240, 185))
                rim_grad.setColorAt(0.5, QColor(72, 232, 206, 95))
                rim_grad.setColorAt(1.0, QColor(135, 248, 230, 155))
                p.setPen(QPen(QBrush(rim_grad), 1.25))
                p.drawPath(path)
            else:
                p.setPen(QPen(QColor(150, 230, 255, 52), 2.6))
                p.drawPath(path)
                rim_grad = QLinearGradient(0, 0, w, h)
                rim_grad.setColorAt(0.0, QColor(255, 255, 255, 195 if tone != "off" else 175))
                rim_grad.setColorAt(0.45, QColor(185, 240, 255, 72))
                rim_grad.setColorAt(1.0, QColor(120, 230, 255, 135))
                p.setPen(QPen(QBrush(rim_grad), 1.25))
                p.drawPath(path)
        elif gm == "frozen":
            rim_c = QColor(130, 245, 225, 140) if tone == "recents_on" else QColor(215, 238, 255, 128)
            p.setPen(QPen(rim_c, 1.15))
            p.drawPath(path)
        else:
            rim_c = QColor(56, 226, 199, 115) if tone == "recents_on" else QColor(255, 255, 255, 68)
            p.setPen(QPen(rim_c, 1.0))
            p.drawPath(path)

        ic = self.icon()
        if not ic.isNull():
            sz = self.iconSize()
            iw, ih = sz.width(), sz.height()
            ix = (w - iw) // 2
            iy = (h - ih) // 2
            ic.paint(p, ix, iy, iw, ih)
        p.end()


class GlassCardFrame(QFrame):
    """Карточка уведомлений и виджетов с Real Liquid Glass и оптическим преломлением."""

    def __init__(self, glass_mode="liquid", radius=20.0, parent=None):
        super().__init__(parent)
        self.glass_mode = glass_mode if glass_mode in ("liquid", "frozen", "soft") else "liquid"
        self.radius = float(radius)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("QFrame { background: transparent; border: none; }")

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 6 or h < 6:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect_f = QRectF(0.8, 0.8, w - 1.6, h - 1.6)
        r = min(self.radius, rect_f.width() / 2.0, rect_f.height() / 2.0)
        path = QPainterPath()
        path.addRoundedRect(rect_f, r, r)
        p.save()
        p.setClipPath(path)
        gm = self.glass_mode
        if gm == "liquid":
            canvas = _find_wallpaper_canvas(self)
            _draw_refracted_backdrop(p, self, canvas, w, h, inset=4)
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0.0, QColor(255, 255, 255, 82))
            g.setColorAt(0.18, QColor(255, 255, 255, 34))
            g.setColorAt(0.65, QColor(20, 30, 52, 92))
            g.setColorAt(1.0, QColor(14, 22, 42, 134))
            p.fillRect(self.rect(), g)
        elif gm == "frozen":
            g = QLinearGradient(0, 0, w, h)
            g.setColorAt(0.0, QColor(215, 238, 255, 64))
            g.setColorAt(1.0, QColor(24, 38, 64, 172))
            p.fillRect(self.rect(), g)
        else:
            p.fillRect(self.rect(), QColor(24, 28, 42, 158))
        p.restore()
        if gm == "liquid":
            p.setPen(QPen(QColor(135, 225, 255, 52), 2.4))
            p.drawPath(path)
            rim = QLinearGradient(0, 0, w, h)
            rim.setColorAt(0.0, QColor(255, 255, 255, 185))
            rim.setColorAt(0.45, QColor(180, 235, 255, 68))
            rim.setColorAt(1.0, QColor(90, 232, 210, 128))
            p.setPen(QPen(QBrush(rim), 1.3))
        elif gm == "frozen":
            p.setPen(QPen(QColor(210, 236, 255, 118), 1.1))
        else:
            p.setPen(QPen(QColor(255, 255, 255, 56), 1.0))
        p.drawPath(path)
        p.end()


'''

src = src[:i0] + new_glass_block + src[i1:]

# 4. Upgrade ALL Views, Panels, Buttons, Wallet, Store, Settings, Taskbar, Start Menu
# Convert settings_view to LiquidGlassPanel too so Settings keeps a rich blurred backdrop!
src = re.sub(
    r"self\.settings_view\s*=\s*QFrame\(self\.canvas\)",
    'self.settings_view = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(12, 16, 32, 178))\n        self.settings_view.setObjectName("settings_view")',
    src,
    count=1,
)

replacements = [
    # Convert wallet_view, store_view, settings_view from opaque QFrame to LiquidGlassPanel!
    (
        'self.wallet_view = QFrame(self.canvas)\n        self.wallet_view.setGeometry(0, 0, self.W, self.H)\n        self.wallet_view.hide()\n\n        self.store_view = QFrame(self.canvas)',
        'self.wallet_view = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(12, 16, 30, 156))\n        self.wallet_view.setObjectName("wallet_view")\n        self.wallet_view.setGeometry(0, 0, self.W, self.H)\n        self.wallet_view.hide()\n\n        self.store_view = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(12, 16, 30, 156))\n        self.store_view.setObjectName("store_view")\n        # replaced_store_view',
    ),
    (
        '# replaced_store_view = QFrame(self.canvas)',
        '# store_view upgraded',
    ),
    (
        'self.bat_lbl.setStyleSheet("background: rgba(50,50,55,0.8); color: #ddd; padding: 3px 10px; border-radius: 7px;")',
        'self.bat_lbl.setStyleSheet("background: rgba(255,255,255,0.14); color: #f8fafc; padding: 3px 12px; border-radius: 11px; border: 1px solid rgba(255,255,255,0.28); font-weight: 600;")',
    ),
    # PC window bar & buttons
    (
        'self.pc_win_bar = QFrame(self.canvas)\n        self.pc_win_bar.setGeometry(0, 0, self.W, 38)\n        self.pc_win_bar.setStyleSheet(\n            "background: rgba(18, 22, 34, 0.94); "\n            "border-bottom: 1px solid rgba(255, 255, 255, 0.12);"\n        )',
        'self.pc_win_bar = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(16, 22, 38, 138))\n        self.pc_win_bar.setGeometry(0, 0, self.W, 38)',
    ),
    ('self.pc_btn_home = QPushButton("_")', 'self.pc_btn_home = LiquidGlassButton("_", radius=11.0)'),
    ('self.pc_btn_home.setStyleSheet("QPushButton { background: rgba(255,255,255,0.08); color: #fff; border-radius: 5px; font-weight: bold; font-size: 11px; border: none; } QPushButton:hover { background: rgba(255,255,255,0.18); }")', 'self.pc_btn_home.setFont(QFont("Sans", 10, QFont.Weight.Bold))'),
    ('self.pc_btn_recents = QPushButton("[]")', 'self.pc_btn_recents = LiquidGlassButton("[]", radius=11.0)'),
    ('self.pc_btn_recents.setStyleSheet("QPushButton { background: rgba(255,255,255,0.08); color: #fff; border-radius: 5px; font-weight: bold; font-size: 10px; border: none; } QPushButton:hover { background: rgba(255,255,255,0.18); }")', 'self.pc_btn_recents.setFont(QFont("Sans", 9, QFont.Weight.Bold))'),
    ('self.pc_btn_close = QPushButton("X")', 'self.pc_btn_close = LiquidGlassButton("X", radius=11.0, accent="danger")'),
    ('self.pc_btn_close.setStyleSheet("QPushButton { background: rgba(224,49,90,0.86); color: #fff; border-radius: 5px; font-weight: bold; font-size: 11px; border: none; } QPushButton:hover { background: #e11d48; }")', 'self.pc_btn_close.setFont(QFont("Sans", 10, QFont.Weight.Bold))'),

    # Windows Taskbar & Start Menu
    (
        'self.win_taskbar = QFrame(self.canvas)\n        self.win_taskbar.setGeometry(0, self.H - 46, self.W, 46)\n        self.win_taskbar.setStyleSheet(\n            "background: rgba(20, 24, 34, 0.92); "\n            "border-top: 1px solid rgba(255, 255, 255, 0.12);"\n        )',
        'self.win_taskbar = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(14, 20, 38, 118), top_only=True)\n        self.win_taskbar.setGeometry(0, self.H - 46, self.W, 46)',
    ),
    ('self.win_start_btn = QPushButton("")', 'self.win_start_btn = LiquidGlassButton("", radius=12.0)'),
    ('self.win_start_btn.setStyleSheet("QPushButton { background: rgba(255,255,255,0.06); border-radius: 6px; border: none; } QPushButton:hover { background: rgba(255,255,255,0.16); }")', 'pass'),
    (
        'self.win_tb_search = QPushButton("Search")\n        self.win_tb_files = QPushButton("Explorer")\n        self.win_tb_browser = QPushButton("Browser")\n        self.win_tb_set = QPushButton("Settings")',
        'self.win_tb_search = LiquidGlassButton("Search", radius=12.0)\n        self.win_tb_files = LiquidGlassButton("Explorer", radius=12.0)\n        self.win_tb_browser = LiquidGlassButton("Browser", radius=12.0)\n        self.win_tb_set = LiquidGlassButton("Settings", radius=12.0)',
    ),
    ('wb.setStyleSheet("QPushButton { background: rgba(255,255,255,0.06); color: #f1f5f9; border-radius: 6px; padding: 0 11px; font-weight: 600; font-size: 11px; border: none; } QPushButton:hover { background: rgba(255,255,255,0.15); }")', 'wb.setFont(QFont("Sans", 10, QFont.Weight.DemiBold))'),
    ('self.win_tray_cc = QPushButton("NET | VOL")', 'self.win_tray_cc = LiquidGlassButton("NET | VOL", radius=11.0)'),
    ('self.win_tray_cc.setStyleSheet("QPushButton { background: transparent; color: #e2e8f0; border-radius: 6px; padding: 0 10px; font-weight: 600; font-size: 10px; border: none; } QPushButton:hover { background: rgba(255,255,255,0.12); }")', 'self.win_tray_cc.setFont(QFont("Sans", 9, QFont.Weight.DemiBold))'),
    ('self.win_tray_clk = QPushButton("12:00")', 'self.win_tray_clk = LiquidGlassButton("12:00", radius=11.0)'),
    ('self.win_tray_clk.setStyleSheet("QPushButton { background: transparent; color: #f8fafc; border-radius: 6px; padding: 0 8px; font-weight: 600; font-size: 10px; border: none; } QPushButton:hover { background: rgba(255,255,255,0.12); }")', 'self.win_tray_clk.setFont(QFont("Sans", 9, QFont.Weight.DemiBold))'),
    (
        'self.win_start_menu = QFrame(self.canvas)\n        self.win_start_menu.setGeometry(max(16, (self.W - 560) // 2), max(16, self.H - 496), min(560, self.W - 32), 440)\n        self.win_start_menu.setStyleSheet(\n            "background: rgba(24, 28, 38, 0.96); "\n            "border-radius: 10px; "\n            "border: 1px solid rgba(255, 255, 255, 0.14);"\n        )',
        'self.win_start_menu = LiquidGlassPanel(self.canvas, radius=24.0, tint_dark=(16, 22, 40, 148))\n        self.win_start_menu.setGeometry(max(16, (self.W - 560) // 2), max(16, self.H - 496), min(560, self.W - 32), 440)',
    ),
    ('self.win_start_search.setStyleSheet("background: rgba(12,15,24,0.92); color: #f8fafc; border-radius: 18px; padding: 0 14px; border: 1px solid rgba(255,255,255,0.14); font-size: 12px;")', 'self.win_start_search.setStyleSheet("background: rgba(255,255,255,0.10); color: #f8fafc; border-radius: 18px; padding: 0 16px; border: 1px solid rgba(255,255,255,0.26); font-size: 12px;")'),

    # Store refresh button -> LiquidGlassButton
    (
        'refresh_btn = QPushButton("Обновить")\n        self.store_refresh_btn = refresh_btn\n        refresh_btn.setFixedHeight(38)\n        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)\n        refresh_btn.setStyleSheet("background: #4c66f5; color: #fff; border-radius: 14px; padding: 0 14px; font-weight: bold;")',
        'refresh_btn = LiquidGlassButton("Обновить", radius=18.0, accent="blue")\n        self.store_refresh_btn = refresh_btn\n        refresh_btn.setFixedHeight(38)\n        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)\n        refresh_btn.setFont(QFont("Sans", 11, QFont.Weight.Bold))',
    ),

    # Wallet buttons -> LiquidGlassButton
    (
        'btn_prev = QPushButton("<")\n        btn_next = QPushButton(">")',
        'btn_prev = LiquidGlassButton("<", radius=14.0)\n        btn_next = LiquidGlassButton(">", radius=14.0)',
    ),
    (
        'for b in (btn_prev, btn_next):\n            b.setFixedSize(36, 30)\n            b.setStyleSheet("background: rgba(255,255,255,0.22); border-radius: 10px; font-weight: bold;")',
        'for b in (btn_prev, btn_next):\n            b.setFixedSize(38, 32)\n            b.setFont(QFont("Sans", 12, QFont.Weight.Bold))',
    ),
    (
        'self.wallet_copy_btn = QPushButton(self.tr("wal_copy"))\n        self.wallet_copy_btn.setFixedHeight(28)\n        self.wallet_copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)\n        self.wallet_copy_btn.setStyleSheet("background: rgba(255,255,255,0.18); border-radius: 9px; padding: 0 10px; font-size: 11px; font-weight: bold;")',
        'self.wallet_copy_btn = LiquidGlassButton(self.tr("wal_copy"), radius=14.0)\n        self.wallet_copy_btn.setFixedHeight(30)\n        self.wallet_copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)\n        self.wallet_copy_btn.setFont(QFont("Sans", 10, QFont.Weight.Bold))',
    ),

    # Settings Home Header + Add Liquid Glass Back Button to Home Settings screen!
    (
        '        self.set_home_hdr = QLabel("Настройки")\n        self.set_home_hdr.setFont(QFont("Sans", 22, QFont.Weight.Bold))\n        h_lay.addWidget(self.set_home_hdr)',
        '        sh_row = QHBoxLayout()\n        self.set_home_back_btn = LiquidGlassButton("<", radius=18.0)\n        self.set_home_back_btn.setFixedSize(40, 36)\n        self.set_home_back_btn.setCursor(Qt.CursorShape.PointingHandCursor)\n        self.set_home_back_btn.setFont(QFont("Sans", 13, QFont.Weight.Bold))\n        self.set_home_back_btn.clicked.connect(lambda: self.animate_to_view("home", self.set_home_back_btn))\n        self.set_home_hdr = QLabel("Настройки")\n        self.set_home_hdr.setFont(QFont("Sans", 22, QFont.Weight.Bold))\n        sh_row.addWidget(self.set_home_back_btn)\n        sh_row.addWidget(self.set_home_hdr, 1)\n        h_lay.addLayout(sh_row)',
    ),
    # Settings main menu row buttons -> Glass styling
    (
        '            row_btn.setStyleSheet(\n                "text-align: left; padding: 0 18px; font-size: 15px; font-weight: bold;"\n                "background: rgba(255,255,255,0.16); border-radius: 18px;"\n            )',
        '            row_btn.setStyleSheet(\n                "QPushButton { text-align: left; padding: 0 18px; font-size: 15px; font-weight: 600;"\n                "background: rgba(255,255,255,0.12); border-radius: 20px; border: 1px solid rgba(255,255,255,0.22); }"\n                "QPushButton:hover { background: rgba(255,255,255,0.20); border: 1px solid rgba(56,226,199,0.65); }"\n            )',
    ),
    # Settings subpage Back button -> LiquidGlassButton
    (
        'b_back = QPushButton(self.tr("btn_back"))\n        b_back.setFixedHeight(36)\n        b_back.setCursor(Qt.CursorShape.PointingHandCursor)\n        b_back.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 12px; padding: 0 12px; font-weight: bold;")',
        'b_back = LiquidGlassButton(self.tr("btn_back"), radius=18.0)\n        b_back.setFixedHeight(36)\n        b_back.setCursor(Qt.CursorShape.PointingHandCursor)\n        b_back.setFont(QFont("Sans", 11, QFont.Weight.Bold))',
    ),
    # OTA Back button -> LiquidGlassButton
    (
        'self.ota_back_btn.setFixedHeight(34)\n        self.ota_back_btn.setCursor(Qt.CursorShape.PointingHandCursor)\n        self.ota_back_btn.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 17px; padding: 0 14px; font-weight: bold;")',
        'self.ota_back_btn.setFixedHeight(34)\n        self.ota_back_btn.setCursor(Qt.CursorShape.PointingHandCursor)\n        self.ota_back_btn.setStyleSheet("QPushButton { background: rgba(255,255,255,0.14); color: #f8fafc; border-radius: 17px; padding: 0 16px; font-weight: 600; border: 1px solid rgba(255,255,255,0.28); } QPushButton:hover { background: rgba(255,255,255,0.24); border: 1px solid rgba(56,226,199,0.65); }")',
    ),
    # CRITICAL FIX: Stop overwriting wallet_view, store_view, settings_view with opaque 2010 solid #141824 / #dfe4ef!
    (
        '        for panel in (self.wallet_view, self.store_view, self.settings_view):\n            panel.setStyleSheet(f"QFrame {{ background: {panel_bg}; color: {fg}; border-radius: 16px; }} QLabel {{ background: transparent; color: {fg}; }}")',
        '        for panel in (self.wallet_view, self.store_view, self.settings_view):\n            panel.setStyleSheet(f"QLabel {{ background: transparent; color: {fg}; }}")\n            panel.update()',
    ),
]

for old_s, new_s in replacements:
    if old_s in src:
        src = src.replace(old_s, new_s, 1)

# Clean up store_view second half if present
src = src.replace('self.store_view = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(12, 16, 30, 156))\n        self.store_view.setObjectName("store_view")\n        # replaced_store_view = QFrame(self.canvas)',
                  'self.store_view = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(12, 16, 30, 156))\n        self.store_view.setObjectName("store_view")')
# If store_view was two lines:
src = src.replace('# replaced_store_view\n        self.store_view.setGeometry', 'self.store_view.setGeometry')

# 5. Global Modern 2026 QSS (slim pill scrollbars, glass inputs, clean lists)
win_init_marker = "        self.setWindowTitle("
if win_init_marker in src and "QScrollBar::handle:vertical" not in src:
    modern_qss = '''        self.setStyleSheet("""
            QScrollBar:vertical { background: transparent; width: 6px; margin: 4px 1px; }
            QScrollBar::handle:vertical { background: rgba(255,255,255,0.24); border-radius: 3px; min-height: 24px; }
            QScrollBar::handle:vertical:hover { background: rgba(56,226,199,0.75); }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; height: 0px; }
            QScrollBar:horizontal { background: transparent; height: 6px; margin: 1px 4px; }
            QScrollBar::handle:horizontal { background: rgba(255,255,255,0.24); border-radius: 3px; min-width: 24px; }
            QScrollBar::handle:horizontal:hover { background: rgba(56,226,199,0.75); }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal, QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: none; width: 0px; }
            QLineEdit, QPlainTextEdit { background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.22); border-radius: 14px; padding: 6px 12px; color: #f8fafc; selection-background-color: #38e2c7; selection-color: #071514; }
            QLineEdit:focus, QPlainTextEdit:focus { border: 1.5px solid rgba(56,226,199,0.85); background: rgba(255,255,255,0.14); }
            QListWidget { background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.16); border-radius: 16px; padding: 4px; outline: none; }
            QListWidget::item { padding: 8px 12px; border-radius: 10px; }
            QListWidget::item:selected { background: rgba(56,226,199,0.26); color: #ffffff; }
            QComboBox { background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.24); border-radius: 12px; padding: 5px 12px; color: #f8fafc; }
        """)
'''
    src = src.replace(win_init_marker, modern_qss + win_init_marker, 1)

open(TARGET, "w", encoding="utf-8").write(src)
py_compile.compile(TARGET, doraise=True)
print("YuriUI 26.0 Complete Liquid Glass Upgrade applied & syntax verified!")
