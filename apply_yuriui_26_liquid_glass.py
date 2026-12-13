#!/usr/bin/env python3
"""
Patch ~/YuriUI_Development/yuriui-suite/yuriui/main.py to YuriUI 26.0
with Real Liquid Glass (optical refraction, creamy multi-pass blur,
cursor-reactive specular highlights, and iridescent glass rims).
Does NOT push to git.
"""

import os
import py_compile
import shutil
import sys

TARGET = os.path.expanduser("~/YuriUI_Development/yuriui-suite/yuriui/main.py")
if len(sys.argv) > 1:
    TARGET = os.path.expanduser(sys.argv[1])

if not os.path.exists(TARGET):
    raise SystemExit(f"main.py not found at: {TARGET}")

backup = TARGET + ".bak_442"
if not os.path.exists(backup):
    shutil.copy2(TARGET, backup)
    print("Backup created:", backup)

src = open(TARGET, encoding="utf-8").read()

# 1. Bump version to 26.0
assert 'YURIUI_VERSION = "4.4.2"' in src, "Expected YURIUI_VERSION = 4.4.2"
src = src.replace('YURIUI_VERSION = "4.4.2"', 'YURIUI_VERSION = "26.0"', 1)

# 2. Upgrade WallpaperCanvas.get_blurred_wallpaper for creamy, artifact-free Liquid Glass blur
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

assert old_blur in src, "Could not find get_blurred_wallpaper block"
src = src.replace(old_blur, new_blur, 1)

# 3. Upgrade BlurredDock, BlurredControlCenter, GlassTileButton, GlassCardFrame with Real Liquid Glass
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
    # Slightly zoomed center for lens magnification feel
    pad = max(2, inset)
    src_rect = QRect(origin.x() + pad, origin.y() + pad, max(1, w - pad * 2), max(1, h - pad * 2))
    p.drawPixmap(QRect(0, 0, w, h), blur_pm, src_rect)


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
            # Liquid caustic lens gradient + top specular sheen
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

            # Inner refraction rim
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

            # Cursor-reactive liquid highlight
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
open(TARGET, "w", encoding="utf-8").write(src)
py_compile.compile(TARGET, doraise=True)
print("Successfully patched YuriUI to v26.0 (Real Liquid Glass)!")
