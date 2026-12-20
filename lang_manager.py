"""YuriUI modular language pack manager.

Core OS ships with built-in English ("en") only.
Russian ("ru") is explicitly rejected/removed.
Additional languages are loaded dynamically from JSON packs in yuriui_data/lang_packs/.
"""
import json
import shutil
from pathlib import Path

BUILTIN_ENGLISH = {
    "app.settings": "Settings",
    "app.store": "YuriStore",
    "app.files": "Files (YFS)",
    "app.wallet": "YP Wallet",
    "app.terminal": "Terminal",
    "app.music": "Music",
    "app.gallery": "Gallery",
    "app.camera": "Camera",
    "lock.unlock_hint": "Swipe up to unlock",
    "cc.title": "Control Center",
    "cc.brightness": "Brightness",
    "cc.volume": "Volume",
    "cc.wifi": "Wi-Fi",
    "cc.bluetooth": "Bluetooth",
    "settings.about": "About System",
    "settings.language": "Language & Packs",
    "settings.animations": "Animations & Presets",
    "settings.display": "Display",
    "settings.updates": "OTA Updates",
    "settings.lang_builtin": "Built-in language: English",
    "settings.lang_install": "Install language pack",
    "settings.lang_remove": "Remove pack",
    "settings.lang_apply": "Apply",
    "settings.lang_restart": "Restart YuriUI to fully apply the language",
    "store.install": "Install",
    "store.open": "Open",
    "store.update": "Update",
    "store.search": "Search apps...",
    "common.save": "Save",
    "common.cancel": "Cancel",
    "common.close": "Close",
    "common.apply": "Apply",
    "common.delete": "Delete",
    "common.loading": "Loading...",
}

BLOCKED_CODES = {"ru", "rus", "russian", "ru_ru", "ru-ru"}


class LanguageManager:
    def __init__(self, base_dir: Path | None = None):
        self.base_dir = Path(base_dir) if base_dir is not None else Path(__file__).resolve().parent
        self.packs_dir = self.base_dir / "yuriui_data" / "lang_packs"
        self.state_file = self.base_dir / "yuriui_data" / "language_state.json"
        self.packs_dir.mkdir(parents=True, exist_ok=True)
        self.active_code = "en"
        self.active_strings = dict(BUILTIN_ENGLISH)
        self._load_state()

    def _load_state(self) -> None:
        if self.state_file.exists():
            try:
                data = json.loads(self.state_file.read_text(encoding="utf-8"))
                code = str(data.get("active_lang", "en")).strip().lower()
                if code in BLOCKED_CODES:
                    code = "en"
                self.set_language(code, save=False)
                return
            except Exception:
                pass
        self.active_code = "en"
        self.active_strings = dict(BUILTIN_ENGLISH)

    def list_installed_packs(self) -> list[dict]:
        result = [
            {
                "code": "en",
                "name": "English (Built-in)",
                "native_name": "English",
                "builtin": True,
            }
        ]
        for p in sorted(self.packs_dir.glob("*.json")):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                code = str(data.get("code", p.stem)).strip().lower()
                if code == "en" or code in BLOCKED_CODES:
                    continue
                result.append(
                    {
                        "code": code,
                        "name": str(data.get("name", code)),
                        "native_name": str(data.get("native_name", code)),
                        "version": str(data.get("version", "1.0.0")),
                        "path": str(p),
                        "builtin": False,
                    }
                )
            except Exception:
                continue
        return result

    def install_pack_file(self, src_json: Path) -> str:
        src = Path(src_json)
        data = json.loads(src.read_text(encoding="utf-8"))
        code = str(data.get("code", src.stem)).strip().lower()
        if not code or code in BLOCKED_CODES:
            raise ValueError(f"Language code '{code}' is not allowed.")
        if code == "en":
            return "en"
        if not isinstance(data.get("strings"), dict):
            raise ValueError("Invalid language pack: missing 'strings' object.")
        dst = self.packs_dir / f"{code}.json"
        shutil.copy2(src, dst)
        return code

    def remove_pack(self, code: str) -> bool:
        c = code.strip().lower()
        if c == "en":
            return False
        target = self.packs_dir / f"{c}.json"
        if target.exists():
            target.unlink()
            if self.active_code == c:
                self.set_language("en", save=True)
            return True
        return False

    def set_language(self, code: str, save: bool = True) -> str:
        c = str(code or "en").strip().lower()
        if c in BLOCKED_CODES or c == "en":
            self.active_code = "en"
            self.active_strings = dict(BUILTIN_ENGLISH)
        else:
            pack_path = self.packs_dir / f"{c}.json"
            if not pack_path.exists():
                self.active_code = "en"
                self.active_strings = dict(BUILTIN_ENGLISH)
            else:
                data = json.loads(pack_path.read_text(encoding="utf-8"))
                merged = dict(BUILTIN_ENGLISH)
                for k, v in data.get("strings", {}).items():
                    if isinstance(k, str) and isinstance(v, str):
                        merged[k] = v
                self.active_code = c
                self.active_strings = merged
        if save:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            self.state_file.write_text(
                json.dumps({"active_lang": self.active_code}, indent=2) + "\n",
                encoding="utf-8",
            )
        return self.active_code

    def t(self, key: str, default: str | None = None) -> str:
        if key in self.active_strings:
            return self.active_strings[key]
        if key in BUILTIN_ENGLISH:
            return BUILTIN_ENGLISH[key]
        return default if default is not None else key
