"""Safe optional sound player using WAV assets in Assests/."""

from __future__ import annotations

from pathlib import Path

try:
    from PyQt6.QtCore import QUrl
    from PyQt6.QtMultimedia import QSoundEffect
except Exception:
    QUrl = None
    QSoundEffect = None


class SoundBank:
    def __init__(self, assets_dir: str | Path, parent=None):
        self.assets_dir = Path(assets_dir) if assets_dir else None
        self._fx: dict[str, object] = {}
        if QSoundEffect is None or QUrl is None or not self.assets_dir or not self.assets_dir.is_dir():
            return
        for key, fname, vol in (
            ("step", "sfx_step.wav", 0.35),
            ("laugh", "sfx_laugh.wav", 0.55),
            ("parry", "sfx_parry.wav", 0.70),
            ("hit", "sfx_hit.wav", 0.75),
        ):
            fp = self.assets_dir / fname
            if fp.is_file():
                try:
                    eff = QSoundEffect(parent)
                    eff.setSource(QUrl.fromLocalFile(str(fp)))
                    eff.setVolume(vol)
                    self._fx[key] = eff
                except Exception:
                    pass

    def play(self, key: str) -> None:
        eff = self._fx.get(key)
        if eff is not None:
            try:
                eff.play()
            except Exception:
                pass
