# YuriUI OS V3 — Guide (English)

[<- Back to Main README](../../../README.md) | [Русский](../RU/README.md) | [Українська](../UK/README.md)

**YuriUI OS V3** is a custom interactive mobile-style OS shell built with **Python + PyQt6**, supporting native `.ypkg` apps, the isolated **YFS** filesystem, **YuriStore**, and headless **QEMU** VM streaming.

Repository: [Igor12joke/YuriUI-Repo](https://github.com/Igor12joke/YuriUI-Repo)

## Key Features

- **Three Glass Styles (`Liquid Glass` / `Frozen Glass` / `Soft Glass`)**: live wallpaper blur, specular highlights, and glow across Control Center, Notification Center, and Dock.
- **60-FPS Animations & iOS-style Stacked Recents**: smooth open/close from app icons with mid-flight interruption, configurable speed (`1X | 2X | 3X`), icon size (`50% | 100% | 150%`), and grid (`4X5 | 4X6 | 5X6`).
- **YFS (Yuri File System)**: isolated `yuriui_data/YFS/` workspace (`Documents`, `Downloads`, `Music`, `Pictures`, `System`) shared by Files, Terminal, Browser, and Music.
- **YuriStore (18 `.ypkg` apps) + OTA**: built-in app store with auto-updates (including **QEMU Headless**, **Music**, **Camera**, **Terminal**, **Yandere 3D**, **BytesFree**, and more).
- **YuriPay**: built-in wallet with `YP` currency, transfers, promo codes, and anti-cheat protection.

## Installation

### Linux (Available Now)

#### 1. System Dependencies

**Arch Linux / EndeavourOS / Manjaro:**
```bash
sudo pacman -S --needed git python python-pip python-pyqt6 qt6-svg xcb-util-cursor python-pyqt6-webengine python-pyqt6-multimedia python-pillow tailscale
```

*(Optional, for **QEMU** in YuriStore):*
```bash
sudo pacman -S --needed qemu-desktop qemu-system-aarch64 edk2-ovmf edk2-aarch64
```

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv python3-pyqt6 python3-pyqt6.qtsvg python3-pyqt6.qtwebengine python3-pyqt6.qtmultimedia python3-pil
```
*(For **BytesFree** and network apps, also install `tailscale`: `curl -fsSL https://tailscale.com/install.sh | sh` on Debian/Ubuntu or `sudo pacman -S --needed tailscale` on Arch.)*


**Fedora:**
```bash
sudo dnf install -y git python3 python3-pip python3-pyqt6 qt6-qtsvg python3-pyqt6-webengine python3-pillow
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

### Termux (Android, Non-Root — Available Now)

> **If using `proot-distro` with Arch Linux (`archlinux`):** inside the container install `pacman -Syu --noconfirm git python python-pip python-pyqt6 qt6-svg xcb-util-cursor python-pillow tailscale`.

Run **without root** using **Termux:X11** and `proot-distro` (Debian).

#### 1. Install Required Android Apps
Download and install from GitHub / F-Droid (avoid the outdated Google Play version):
- **Termux**
- **Termux:X11**

#### 2. Set Up Termux & Install Debian (No Root)
Open **Termux** and run:
```bash
pkg update && pkg upgrade -y
pkg install -y x11-repo
pkg install -y termux-x11-nightly proot-distro pulseaudio
proot-distro install debian
```

#### 3. Install YuriUI Inside Debian
Log into the container with shared `/tmp`:
```bash
proot-distro login debian --shared-tmp
```
Inside Debian, install dependencies and clone the repository:
```bash
apt update && apt upgrade -y
apt install -y git python3 python3-pip python3-pyqt6 python3-pyqt6.qtsvg python3-pyqt6.qtwebengine python3-pyqt6.qtmultimedia python3-pil
git clone https://github.com/Igor12joke/YuriUI-Repo.git
cd YuriUI-Repo
```

#### 4. Launch YuriUI on Your Phone Screen
1. In Termux, start the X11 server and switch to the **Termux:X11** app:
```bash
termux-x11 :0 &
```
2. Enter Debian and launch YuriUI:
```bash
proot-distro login debian --shared-tmp
export DISPLAY=:0
export QT_QPA_PLATFORM=xcb
export QTWEBENGINE_DISABLE_SANDBOX=1
cd YuriUI-Repo && python3 main.py
```

### Windows 11 (Available Now — Confirmed Stable)

YuriUI is tested and **runs stably on Windows 11**, including the main Liquid Glass shell, WebEngine apps, animation stack, and console XMB mode (`--xmb` / `F10`).

#### 1. Install Python 3.11+ and Git
Install **Python 3.11 or 3.12 (64-bit)** from [python.org](https://www.python.org/downloads/windows/) (make sure **Add python.exe to PATH** is checked) or via `winget` in PowerShell:
```powershell
winget install Python.Python.3.12
winget install Git.Git
```

#### 2. Clone & Run (PowerShell)
```powershell
git clone https://github.com/Igor12joke/YuriUI-Repo.git
cd YuriUI-Repo
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

*(To launch directly in XMB console mode, run `python main.py --xmb` or press `F10` inside YuriUI.)*

### Other Platforms

| Platform | Status | Notes |
| :--- | :--- | :--- |
| **Linux** | Ready | See guide above |
| **Termux (Non-Root, Android)** | Ready | See guide above (`Termux:X11` + `proot-distro`) |
| **Windows 11** | Ready (Stable) | Tested and verified, see guide above (Python 3.11+) |
| **macOS** | Soon | Apple Silicon & Intel support via PyQt6 |
| **iOS** | Soon | Planned |
## Hotkeys & Gestures

- **`X`** — close active app or overlay.
- **`Esc`** — lock screen.
- **`+` / `-`** — volume up / down.
- **Bottom Gesture Pill** — drag up to go home; drag and hold for **Recents**.
- **Status Bar** — tap/pull clock for Notification Center, battery for Control Center.

- **QEMU Setup (Linux & Windows)**: [Guides/Language/EN/QEMU.md](QEMU.md)

## Emergency Update

If YuriUI fails to start, freezes, or won't exit after an OTA update or local edit:

1. **Force-stop YuriUI** (press `Ctrl + C` in the terminal or run in another tab):
```bash
pkill -f main.py
```

2. **Reset files to the latest GitHub release (if cloned via `git`):**
```bash
cd YuriUI-Repo && git fetch origin && git reset --hard origin/master
```

3. **Or download `main.py` and `ota.json` directly (bypassing CDN cache):**
```bash
cd YuriUI-Repo
curl -L "https://raw.githubusercontent.com/Igor12joke/YuriUI-Repo/master/main.py?t=$(date +%s)" -o main.py
curl -L "https://raw.githubusercontent.com/Igor12joke/YuriUI-Repo/master/ota.json?t=$(date +%s)" -o ota.json
```

4. **Temporarily switch to an older commit (to test a previous version):**
```bash
git log --oneline -n 20
git checkout -f <COMMIT_HASH>
# Return to the latest version:
git checkout -f master
```
