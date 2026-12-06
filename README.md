# YuriUI OS V3

Mobile-style Linux/Windows shell built with **Python + PyQt6**, featuring HyperOS-inspired blur animations, a native `.ypkg` App Store (**YuriStore**), **YuriPay** wallet with anti-cheat protection, and **BytesFree** cloud gaming client.

## Features
- **HyperOS Launcher & Animations:** 4x5 swipeable pages, blurred Dock, Lock Screen (4-6 digit PIN + built-in On-Screen Keyboard), Control Center (Wi-Fi via `nmcli`, Bluetooth via `bluetoothctl`, Brightness, Volume, Theme, DND), Notification Center, and Recents app switcher with background persistence.
- **Multilingual UI:** Full **RU / UK / EN** localization across the OS and YuriStore apps.
- **YuriStore (`.ypkg`):** Native PyQt6 apps (Telegram, Music, Weather, Terminal, Paint, SysMon, 2048, Camera, Voice Recorder, Calendar, Converter, Tasks, Snake YP, PassGen, YP Catcher, BytesFree Cloud).
- **YuriPay Wallet:** Transfers by ID, promo codes, daily bonus, transaction history, and HMAC-SHA256 anti-cheat verification.
- **OTA Updates:** Built-in instant updates via GitHub API.

## Quick Start
```bash
pip install -r requirements.txt
python main.py
```

## Shortcuts & Gestures
- `ESC` — Lock Screen
- `+` / `-` — Volume HUD
- Swipe down from status bar — Control Center / Notification Center
- Swipe up from bottom pill — Home / Recents (hold ~0.3s)
