#!/usr/bin/env python3
"""YuriUI App Builder (ypkg_builder.py) for YuriUI 26.0+ .ypkg structure."""

from __future__ import annotations

import argparse
import ast
import io
import re
import sys
import zipfile
from pathlib import Path

REQUIRED_DIRS = ("Assests", "Bins", "Libs")
REQUIRED_FILES = ("name.txt", "runme.script", "manifest.ini")
DEFAULT_DEVICES = "tablet, pc, mobile, handheld"

QT6_TEMPLATE = '''from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class YuriApp(QWidget):
    def __init__(self, yuri_api, parent=None):
        super().__init__(parent)
        self.api = yuri_api
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(12)

        title = QLabel("{app_name}")
        title.setFont(QFont("Sans", 18, QFont.Weight.Bold))
        lay.addWidget(title)

        info = QLabel("YuriUI 26.0 App Package (Assests + Libs + manifest.ini)")
        info.setWordWrap(True)
        lay.addWidget(info)

        btn = QPushButton("Ping YuriAPI")
        btn.clicked.connect(lambda: self.api.show_toast("{app_name}", "Hello from runme.script!"))
        lay.addWidget(btn)
        lay.addStretch()
'''

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{app_name}</title>
  <style>
    body {{
      margin: 0;
      padding: 24px;
      font-family: sans-serif;
      background: #101624;
      color: #f3f6ff;
    }}
    .card {{
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.18);
      border-radius: 18px;
      padding: 20px;
    }}
  </style>
</head>
<body>
  <div class="card">
    <h2>{app_name}</h2>
    <p>Running from runme.script inside YuriUI .ypkg</p>
  </div>
</body>
</html>
'''

DEFAULT_ICON_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#4c66f5"/>
      <stop offset="100%" stop-color="#38e2c7"/>
    </linearGradient>
  </defs>
  <rect width="128" height="128" rx="30" fill="url(#g)"/>
  <circle cx="64" cy="64" r="28" fill="rgba(255,255,255,0.22)"/>
  <circle cx="64" cy="64" r="14" fill="#ffffff"/>
</svg>
'''


def detect_newest_yuriui_version(main_py: Path | None = None) -> str:
    candidates = []
    if main_py is not None:
        candidates.append(Path(main_py))
    cwd = Path.cwd()
    script_dir = Path(__file__).resolve().parent
    candidates.extend([
        cwd / "main.py",
        script_dir / "main.py",
        Path.home() / "YuriUI_Development" / "yuriui-suite" / "yuriui" / "main.py",
    ])
    for cand in candidates:
        if cand.is_file():
            try:
                text = cand.read_text(encoding="utf-8", errors="replace")
                m = re.search(r'^\s*YURIUI_VERSION\s*=\s*["\']([^"\']+)["\']', text, re.MULTILINE)
                if m:
                    return m.group(1).strip()
            except OSError:
                pass
    return "26.0"


def format_manifest(
    supported_devices: str,
    ver_of_app: str,
    min_ver: str,
    newest_ver: str,
) -> str:
    devs = supported_devices.strip().strip('"').strip("'") or DEFAULT_DEVICES
    return (
        f'supported_devices : "{devs}"\n'
        f"ver_of_app : {ver_of_app.strip()}\n"
        f"supported_yuriui_versioms : {min_ver.strip()} ~ {newest_ver.strip()}\n"
    )


def parse_manifest(text: str) -> dict[str, str]:
    data: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        sep = ":" if ":" in line else ("=" if "=" in line else None)
        if not sep:
            continue
        k, v = line.split(sep, 1)
        key = k.strip().lower()
        val = v.strip().strip('"').strip("'")
        data[key] = val
    return data


def scaffold_app(
    app_dir: Path,
    app_name: str,
    ver_of_app: str = "1.0",
    min_ver: str = "26.0",
    supported_devices: str = DEFAULT_DEVICES,
    app_type: str = "qt6",
    main_py: Path | None = None,
) -> Path:
    newest_ver = detect_newest_yuriui_version(main_py)
    app_dir.mkdir(parents=True, exist_ok=True)
    (app_dir / "Assests").mkdir(exist_ok=True)
    (app_dir / "Libs").mkdir(exist_ok=True)
    (app_dir / "Bins").mkdir(exist_ok=True)
    (app_dir / "Libs" / "__init__.py").write_text("# App libraries\n", encoding="utf-8")
    (app_dir / "name.txt").write_text(app_name.strip() + "\n", encoding="utf-8")

    icon_file = app_dir / "Assests" / "icon.svg"
    if not icon_file.exists():
        icon_file.write_text(DEFAULT_ICON_SVG, encoding="utf-8")

    runme = app_dir / "runme.script"
    if not runme.exists():
        tpl = HTML_TEMPLATE if app_type == "html" else QT6_TEMPLATE
        runme.write_text(tpl.format(app_name=app_name.strip()), encoding="utf-8")

    manifest_text = format_manifest(supported_devices, ver_of_app, min_ver, newest_ver)
    (app_dir / "manifest.ini").write_text(manifest_text, encoding="utf-8")
    return app_dir


def _update_manifest_newest_ver(app_dir: Path, newest_ver: str) -> None:
    man_path = app_dir / "manifest.ini"
    parsed = parse_manifest(man_path.read_text(encoding="utf-8", errors="replace"))
    devs = parsed.get("supported_devices", DEFAULT_DEVICES)
    ver_app = parsed.get("ver_of_app", parsed.get("ver", "1.0"))
    range_str = parsed.get("supported_yuriui_versioms", f"{newest_ver} ~ {newest_ver}")
    min_ver = range_str.split("~")[0].strip() if "~" in range_str else range_str.strip()
    if not min_ver:
        min_ver = newest_ver
    man_path.write_text(format_manifest(devs, ver_app, min_ver, newest_ver), encoding="utf-8")


def validate_app_dir(app_dir: Path) -> list[str]:
    errors: list[str] = []
    for d in REQUIRED_DIRS:
        if not (app_dir / d).is_dir():
            errors.append(f"Missing directory: {d}/")
    for f in REQUIRED_FILES:
        if not (app_dir / f).is_file():
            errors.append(f"Missing file: {f}")

    runme = app_dir / "runme.script"
    if runme.is_file():
        code = runme.read_text(encoding="utf-8", errors="replace")
        stripped = code.lstrip().lower()
        is_html = stripped.startswith("<!doctype") or stripped.startswith("<html") or (
            stripped.startswith("<") and "class YuriApp" not in code
        )
        if not is_html:
            try:
                ast.parse(code, filename=str(runme))
            except SyntaxError as exc:
                errors.append(f"SyntaxError in runme.script line {exc.lineno}: {exc.msg}")

    libs_dir = app_dir / "Libs"
    if libs_dir.is_dir():
        for pyf in libs_dir.rglob("*.py"):
            try:
                ast.parse(pyf.read_text(encoding="utf-8", errors="replace"), filename=str(pyf))
            except SyntaxError as exc:
                errors.append(f"SyntaxError in {pyf.relative_to(app_dir)} line {exc.lineno}: {exc.msg}")

    return errors


def build_ypkg(
    app_dir: Path,
    output_path: Path | None = None,
    main_py: Path | None = None,
) -> Path:
    app_dir = app_dir.resolve()
    newest_ver = detect_newest_yuriui_version(main_py)

    if (app_dir / "manifest.ini").is_file():
        _update_manifest_newest_ver(app_dir, newest_ver)

    errors = validate_app_dir(app_dir)
    if errors:
        raise ValueError("Validation failed:\n  - " + "\n  - ".join(errors))

    if output_path is None:
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", app_dir.name).strip("_").lower() or "app"
        output_path = app_dir.parent / f"{slug}.ypkg"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for req_dir in REQUIRED_DIRS:
            zf.writestr(f"{req_dir}/", "")
        for p in sorted(app_dir.rglob("*")):
            rel = p.relative_to(app_dir)
            if any(part == "__pycache__" or part.endswith(".pyc") for part in rel.parts):
                continue
            arc = rel.as_posix()
            if p.is_dir():
                if arc not in REQUIRED_DIRS:
                    zf.writestr(arc + "/", "")
            else:
                zf.write(p, arcname=arc)
    return output_path


def migrate_legacy_ypkg(
    ypkg_path: Path,
    main_py: Path | None = None,
    default_ver: str = "1.0",
    default_min_ver: str = "26.0",
) -> Path:
    newest_ver = detect_newest_yuriui_version(main_py)
    with zipfile.ZipFile(ypkg_path, "r") as zf:
        names = set(zf.namelist())
        if "runme.script" in names and "manifest.ini" in names:
            man_txt = zf.read("manifest.ini").decode("utf-8", errors="replace")
            parsed = parse_manifest(man_txt)
            devs = parsed.get("supported_devices", DEFAULT_DEVICES)
            ver_app = parsed.get("ver_of_app", parsed.get("ver", default_ver))
            rng = parsed.get("supported_yuriui_versioms", f"{default_min_ver} ~ {newest_ver}")
            min_v = rng.split("~")[0].strip() if "~" in rng else default_min_ver
            new_man = format_manifest(devs, ver_app, min_v, newest_ver)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as out_zf:
                if not any(n.startswith("Assests/") for n in names):
                    out_zf.writestr("Assests/", "")
                if not any(n.startswith("Bins/") for n in names):
                    out_zf.writestr("Bins/", "")
                if not any(n.startswith("Libs/") for n in names):
                    out_zf.writestr("Libs/", "")
                for item in zf.infolist():
                    if item.filename == "manifest.ini":
                        out_zf.writestr("manifest.ini", new_man)
                    else:
                        out_zf.writestr(item, zf.read(item.filename))
            ypkg_path.write_bytes(buf.getvalue())
            return ypkg_path

        code = b""
        for cand in ("app.py", "code.ycide", "index.html", "game.html"):
            if cand in names:
                code = zf.read(cand)
                break
        if not code:
            raise ValueError(f"No entrypoint found in {ypkg_path.name}")

        app_name = ypkg_path.stem
        if "name.txt" in names:
            app_name = zf.read("name.txt").decode("utf-8", errors="replace").strip() or app_name

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as out_zf:
            out_zf.writestr("Assests/", "")
            out_zf.writestr("Libs/", "")
            out_zf.writestr("name.txt", app_name + "\n")
            out_zf.writestr("runme.script", code)
            out_zf.writestr(
                "manifest.ini",
                format_manifest(DEFAULT_DEVICES, default_ver, default_min_ver, newest_ver),
            )
            skip = {"app.py", "code.ycide", "index.html", "game.html", "name.txt", "manifest.ini"}
            for item in zf.infolist():
                fn = item.filename
                if fn in skip or fn.endswith("/"):
                    continue
                if fn.startswith("Assests/") or fn.startswith("Bins/") or fn.startswith("Libs/"):
                    out_zf.writestr(fn, zf.read(fn))
                elif fn in ("icon.png", "icon.svg", "game_icon.svg") or fn.lower().endswith(
                    (".png", ".svg", ".jpg", ".jpeg", ".webp", ".wav", ".ogg", ".mp3", ".json")
                ):
                    out_zf.writestr(f"Assests/{fn}", zf.read(fn))
                elif fn.endswith(".py"):
                    out_zf.writestr(f"Libs/{fn}", zf.read(fn))
                else:
                    out_zf.writestr(f"Assests/{fn}", zf.read(fn))
        ypkg_path.write_bytes(buf.getvalue())
    return ypkg_path


def inspect_ypkg(ypkg_path: Path) -> None:
    with zipfile.ZipFile(ypkg_path, "r") as zf:
        names = zf.namelist()
        print(f"Package: {ypkg_path}")
        print(f"Entries ({len(names)}):")
        for n in names:
            print(f"  - {n}")
        if "manifest.ini" in names:
            print("\nmanifest.ini:")
            print(zf.read("manifest.ini").decode("utf-8", errors="replace").rstrip())
        if "name.txt" in names:
            print("\nname.txt:", zf.read("name.txt").decode("utf-8", errors="replace").strip())


def interactive_wizard() -> None:
    print("=== YuriUI App Builder (ypkg_builder) ===")
    newest = detect_newest_yuriui_version()
    print(f"Detected YURIUI_VERSION (newest_ver): {newest}")
    action = input("Action [new / build / migrate-store / inspect] (default: new): ").strip().lower() or "new"
    if action == "new":
        folder = Path(input("Project folder path (e.g. ./my_app): ").strip() or "./my_app")
        name = input("App display name (e.g. My App): ").strip() or folder.name
        ver = input("App version (ver_of_app, default 1.0): ").strip() or "1.0"
        min_v = input(f"Min supported YuriUI version (default {newest}): ").strip() or newest
        devs = input(f"Supported devices (default: {DEFAULT_DEVICES}): ").strip() or DEFAULT_DEVICES
        atype = input("Type [qt6 / html] (default qt6): ").strip().lower() or "qt6"
        scaffold_app(folder, name, ver, min_v, devs, atype)
        print(f"Created project at {folder}")
        do_build = input("Build .ypkg now? [Y/n]: ").strip().lower()
        if do_build in ("", "y", "yes"):
            out = build_ypkg(folder)
            print(f"Built: {out}")
    elif action == "build":
        folder = Path(input("Project folder path: ").strip())
        out = build_ypkg(folder)
        print(f"Built: {out}")
    elif action == "migrate-store":
        sdir = Path(input("Store dir (default store_apps): ").strip() or "store_apps")
        for p in sorted(sdir.glob("*.ypkg")):
            migrate_legacy_ypkg(p)
            print(f"Migrated: {p}")
    elif action == "inspect":
        p = Path(input("Path to .ypkg: ").strip())
        inspect_ypkg(p)
    else:
        print("Unknown action.")


def main() -> int:
    parser = argparse.ArgumentParser(description="YuriUI 26.0 App Builder (.ypkg)")
    parser.add_argument("--main-py", type=Path, default=None, help="Path to main.py for YURIUI_VERSION detection")
    sub = parser.add_subparsers(dest="cmd")

    p_new = sub.add_parser("new", help="Create a new YuriUI app project folder")
    p_new.add_argument("dir", type=Path, help="Target project directory")
    p_new.add_argument("--name", required=True, help="App name for name.txt")
    p_new.add_argument("--ver", default="1.0", help="ver_of_app")
    p_new.add_argument("--min-ver", default="26.0", help="Minimum supported YuriUI version")
    p_new.add_argument("--devices", default=DEFAULT_DEVICES, help="Supported devices list")
    p_new.add_argument("--type", choices=("qt6", "html"), default="qt6", help="Template type")

    p_build = sub.add_parser("build", help="Validate and package a project folder into .ypkg")
    p_build.add_argument("dir", type=Path, help="Project directory")
    p_build.add_argument("-o", "--output", type=Path, default=None, help="Output .ypkg path")

    p_mig = sub.add_parser("migrate-store", help="Convert legacy .ypkg files in a directory to new format")
    p_mig.add_argument("--store-dir", type=Path, default=Path("store_apps"), help="Directory with .ypkg files")

    p_ins = sub.add_parser("inspect", help="Inspect a .ypkg package")
    p_ins.add_argument("pkg", type=Path, help="Path to .ypkg file")

    args = parser.parse_args()
    if args.cmd is None:
        interactive_wizard()
        return 0

    if args.cmd == "new":
        scaffold_app(args.dir, args.name, args.ver, args.min_ver, args.devices, args.type, args.main_py)
        print(f"Created app project: {args.dir} (newest_ver={detect_newest_yuriui_version(args.main_py)})")
    elif args.cmd == "build":
        out = build_ypkg(args.dir, args.output, args.main_py)
        print(f"Built package: {out}")
    elif args.cmd == "migrate-store":
        if not args.store_dir.is_dir():
            print(f"Store dir not found: {args.store_dir}", file=sys.stderr)
            return 1
        for p in sorted(args.store_dir.glob("*.ypkg")):
            migrate_legacy_ypkg(p, args.main_py)
            print(f"Migrated: {p.name}")
    elif args.cmd == "inspect":
        inspect_ypkg(args.pkg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
