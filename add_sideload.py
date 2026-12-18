#!/usr/bin/env python3
"""Adds/upgrades in-UI YFS Sideload (.ypkg) picker via show_system_modal in main.py."""

from __future__ import annotations

import ast
import re
import shutil
import sys
from pathlib import Path

SIDELOAD_BTN_CODE = '''        sideload_btn = QPushButton("+ .ypkg")
        self.store_sideload_btn = sideload_btn
        sideload_btn.setFixedHeight(38)
        sideload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        sideload_btn.setStyleSheet(
            "background: rgba(56, 226, 199, 0.22); color: #38e2c7; "
            "border: 1.5px solid #38e2c7; border-radius: 14px; padding: 0 12px; font-weight: bold;"
        )
        sideload_btn.clicked.connect(self._sideload_ypkg_dialog)
        top.addWidget(sideload_btn)
        top.addWidget(refresh_btn)'''

SIDELOAD_METHOD_CODE = '''    def _sideload_ypkg_dialog(self):
        yfs_root = DATA_DIR / "YFS"
        yfs_root.mkdir(parents=True, exist_ok=True)
        for sub in ("Downloads", "Documents", "Pictures", "Music"):
            (yfs_root / sub).mkdir(exist_ok=True)

        pkgs = sorted(yfs_root.rglob("*.ypkg"), key=lambda p: p.stat().st_mtime, reverse=True)
        lang = str(self.state.get("lang", "ru")).lower()
        title_txt = {
            "ru": "Установка .ypkg из YFS",
            "uk": "Встановлення .ypkg з YFS",
            "en": "Sideload .ypkg from YFS",
        }.get(lang, "Sideload .ypkg from YFS")

        def build(lay):
            hint = QLabel(f"YFS:/  ({len(pkgs)} .ypkg)")
            hint.setStyleSheet("font-size: 12px; opacity: 0.78; background: transparent;")
            lay.addWidget(hint)

            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setFrameShape(QFrame.Shape.NoFrame)
            sc.setStyleSheet("background: transparent;")
            host = QWidget()
            host.setStyleSheet("background: transparent;")
            v = QVBoxLayout(host)
            v.setContentsMargins(2, 2, 2, 2)
            v.setSpacing(8)

            if not pkgs:
                empty_msg = {
                    "ru": "В YFS пока нет .ypkg файлов.\\nПоложи пакет в YFS/Downloads или в корень YFS.",
                    "uk": "У YFS поки немає .ypkg файлів.\\nПоклади пакет у YFS/Downloads або в корінь YFS.",
                    "en": "No .ypkg files found in YFS.\\nPut a package into YFS/Downloads or YFS root.",
                }.get(lang, "No .ypkg files found in YFS.")
                em = QLabel(empty_msg)
                em.setWordWrap(True)
                em.setAlignment(Qt.AlignmentFlag.AlignCenter)
                em.setStyleSheet("padding: 24px 10px; opacity: 0.75; font-size: 12px; background: transparent;")
                v.addWidget(em)
            else:
                for p in pkgs:
                    rel = p.relative_to(yfs_root).as_posix()
                    pkg_name = p.stem
                    pkg_ver = ""
                    try:
                        with zipfile.ZipFile(p, "r") as zf:
                            znames = zf.namelist()
                            if "name.txt" in znames:
                                pkg_name = zf.read("name.txt").decode("utf-8", errors="replace").strip() or pkg_name
                            if "manifest.ini" in znames:
                                man = self._parse_ypkg_manifest(zf.read("manifest.ini").decode("utf-8", errors="replace"))
                                pkg_ver = man.get("ver_of_app", man.get("ver", ""))
                    except Exception:
                        pass

                    size_kb = max(1, p.stat().st_size // 1024)
                    card = QFrame()
                    card.setStyleSheet(
                        "QFrame { background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.20); border-radius: 16px; }"
                    )
                    cl = QHBoxLayout(card)
                    cl.setContentsMargins(12, 10, 12, 10)
                    cl.setSpacing(10)

                    info_col = QVBoxLayout()
                    info_col.setSpacing(2)
                    ver_tag = f" v{pkg_ver}" if pkg_ver else ""
                    t_lbl = QLabel(f"{pkg_name}{ver_tag}")
                    t_lbl.setStyleSheet("font-size: 13px; font-weight: bold; background: transparent; border: none;")
                    sub_lbl = QLabel(f"YFS:/{rel}  ({size_kb} KB)")
                    sub_lbl.setStyleSheet("font-size: 11px; opacity: 0.72; background: transparent; border: none;")
                    info_col.addWidget(t_lbl)
                    info_col.addWidget(sub_lbl)

                    inst_btn = QPushButton("Install" if lang == "en" else ("Встановити" if lang == "uk" else "Установить"))
                    inst_btn.setFixedHeight(34)
                    inst_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                    inst_btn.setStyleSheet(
                        "QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #38e2c7); "
                        "color: #fff; border: none; border-radius: 12px; padding: 0 14px; font-weight: bold; }"
                    )
                    def _do_install(_, path_str=str(p), pname=pkg_name, vstr=pkg_ver):
                        self._pending_pkg_version = vstr
                        self._install_ypkg_file(path_str, fallback_name=pname)
                        if hasattr(self, "_close_system_modal"):
                            self._close_system_modal()
                    inst_btn.clicked.connect(_do_install)

                    cl.addLayout(info_col, 1)
                    cl.addWidget(inst_btn)
                    v.addWidget(card)

            v.addStretch()
            sc.setWidget(host)
            lay.addWidget(sc, 1)

        self.show_system_modal(title_txt, build)

'''


def patch_sideload(main_py: Path) -> None:
    text = main_py.read_text(encoding="utf-8")
    shutil.copy2(main_py, main_py.with_name("main.py.bak_yfs_sideload"))

    if "store_sideload_btn" not in text:
        target = "        top.addWidget(refresh_btn)"
        if target not in text:
            raise RuntimeError("Could not find 'top.addWidget(refresh_btn)' in build_store_view")
        text = text.replace(target, SIDELOAD_BTN_CODE, 1)

    old_method = re.compile(
        r"    def _sideload_ypkg_dialog\(self\):.*?(?=\n    def _parse_ypkg_manifest\(|\n    def _install_ypkg_file\()",
        re.DOTALL,
    )
    if old_method.search(text):
        text = old_method.sub(lambda _m: SIDELOAD_METHOD_CODE.rstrip("\n"), text, count=1)
    else:
        m_inst = re.search(r"^    def _install_ypkg_file\(", text, re.MULTILINE)
        if not m_inst:
            raise RuntimeError("Could not find _install_ypkg_file in main.py")
        text = text[:m_inst.start()] + SIDELOAD_METHOD_CODE + text[m_inst.start():]

    ast.parse(text, filename=str(main_py))
    main_py.write_text(text, encoding="utf-8")
    print(f"In-UI YFS Sideload picker installed in {main_py}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd() / "main.py"
    patch_sideload(target)
