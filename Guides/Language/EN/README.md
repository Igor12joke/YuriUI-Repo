# YuriUI OS V3 — Guide (English)

[<- Back to Main README](../../../README.md) | [Русский](../RU/README.md) | [Українська](../UK/README.md)

**YuriUI OS V3** is a custom interactive mobile-style OS shell built with **Python + PyQt6**, supporting native `.ypkg` apps, the isolated **YFS** filesystem, **YuriStore**, and headless **QEMU** VM streaming.

Repository: [Igor12joke/YuriUI-Repo](https://github.com/Igor12joke/YuriUI-Repo)

## Key Features

* **Three Glass Styles (`Liquid Glass` / `Frozen Glass` / `Soft Glass`)**: live wallpaper blur, specular highlights, and glow across Control Center, Notification Center, and Dock.
* **60-FPS Animations & iOS-style Stacked Recents**: smooth open/close from app icons with mid-flight interruption, configurable speed (`1X | 2X | 3X`), icon size (`50% | 100% | 150%`), and grid (`4X5 | 4X6 | 5X6`).
* **YFS (Yuri File System)**: isolated `yuriui_data/YFS/` workspace (`Documents`, `Downloads`, `Music`, `Pictures`, `System`) shared by Files, Terminal, Browser, and Music.
* **YuriStore (18 `.ypkg` apps) + OTA**: built-in app store with auto-updates (including **QEMU Headless**, **Music**, **Camera**, **Terminal**, **Yandere 3D**, **BytesFree**, and more).
* **YuriPay**: built-in wallet with `YP` currency, transfers, promo codes, and anti-cheat protection.

## Installation

### Linux (Available Now)

#### 1. System Dependencies

**Arch Linux / EndeavourOS / Manjaro:**
```bash
sudo pacman -S --needed git python python-pip python-pyqt6 python-pyqt6-webengine python-pyqt6-multimedia python-pillow
```

*(Optional, for **QEMU** in YuriStore):*
```bash
sudo pacman -S --needed qemu-desktop qemu-system-aarch64 edk2-ovmf edk2-aarch64
```

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv python3-pyqt6 python3-pyqt6.qtwebengine python3-pyqt6.qtmultimedia python3-pil
```

**Fedora:**
```bash
sudo dnf install -y git python3 python3-pip python3-pyqt6 python3-pyqt6-webengine python3-pillow
```

#### 2. Clone & Run

```bash
git clone https://github.com/Igor12joke/YuriUI-Repo.git
cd YuriUI-Repo
python main.py
```

Using `pip` inside a virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Other Platforms

| Platform | Status | Notes |
| :--- | :--- | :--- |
| **Termux (Non-Root, Android)** | Soon | Non-root setup via `Termux:X11` + `proot-distro` |
| **Windows** | Soon | Native installer / Python 3.11+ runner |
| **macOS** | Soon | Apple Silicon & Intel support via PyQt6 |
| **iOS** | Soon | Planned |

## Hotkeys & Gestures

* **`X`** — close active app or overlay.
* **`Esc`** — lock screen.
* **`+` / `-`** — volume up / down.
* **Bottom Gesture Pill** — drag up to go home; drag and hold for **Recents**.
* **Status Bar** — tap/pull clock for Notification Center, battery for Control Center.
