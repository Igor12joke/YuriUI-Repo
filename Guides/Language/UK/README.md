# YuriUI OS V3 — Посібник (Українська)

[<- Назад до README](../../../README.md) | [English](../EN/README.md) | [Русский](../RU/README.md)

**YuriUI OS V3** — кастомна інтерактивна мобільна оболонка на **Python + PyQt6** із підтримкою нативних `.ypkg`-застосунків, ізольованою файловою системою **YFS**, магазином **YuriStore** та вбудованим стримінгом віртуальних машин **QEMU**.

Репозиторій: [Igor12joke/YuriUI-Repo](https://github.com/Igor12joke/YuriUI-Repo)

## Основні можливості

- **Три стилі скла (`Liquid Glass` / `Frozen Glass` / `Soft Glass`)**: живе розмиття шпалер, спекулярні відблиски (Highlights) та світіння (Glow) у шторці керування, центрі сповіщень і доку.
- **60-FPS анімації та iOS-стек Недавніх**: плавне відкриття/згортання з іконок із перехопленням на льоту, налаштування швидкості (`1X | 2X | 3X`), розміру іконок (`50% | 100% | 150%`) і сітки (`4X5 | 4X6 | 5X6`), карусель недавніх зі свайпом.
- **YFS (Yuri File System)**: ізольований простір `yuriui_data/YFS/` (`Documents`, `Downloads`, `Music`, `Pictures`, `System`), єдиний для Файлів, Термінала, Браузера й Музики.
- **YuriStore (18 `.ypkg` програм) + OTA**: вбудований магазин з автооновленнями (включно з **QEMU Headless**, **Музикою**, **Камерою**, **Терміналом**, **Yandere 3D**, **BytesFree** тощо).
- **YuriPay**: вбудований гаманець із валютою `YP`, переказами, промокодами та захистом балансу.

## Встановлення

### Linux (Доступно зараз)

#### 1. Системні залежності

**Arch Linux / EndeavourOS / Manjaro:**
```bash
sudo pacman -S --needed git python python-pip python-pyqt6 qt6-svg xcb-util-cursor python-pyqt6-webengine python-pyqt6-multimedia python-pillow tailscale
```

*(Опційно, для програми **QEMU** у YuriStore):*
```bash
sudo pacman -S --needed qemu-desktop qemu-system-aarch64 edk2-ovmf edk2-aarch64
```

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv python3-pyqt6 python3-pyqt6.qtsvg python3-pyqt6.qtwebengine python3-pyqt6.qtmultimedia python3-pil
```
*(Для **BytesFree** та мережевих програм додатково встановіть `tailscale`: `curl -fsSL https://tailscale.com/install.sh | sh` на Debian/Ubuntu або `sudo pacman -S --needed tailscale` на Arch.)*


**Fedora:**
```bash
sudo dnf install -y git python3 python3-pip python3-pyqt6 qt6-qtsvg python3-pyqt6-webengine python3-pillow
```

#### 2. Клонування та запуск

```bash
git clone https://github.com/Igor12joke/YuriUI-Repo.git
cd YuriUI-Repo
python main.py
```

Якщо встановлюєш залежності через `pip` (усередині `venv`):
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Termux (Android, Non-Root — Доступно зараз)

> **Якщо використовуєте `proot-distro` з Arch Linux (`archlinux`):** всередині контейнера встановіть `pacman -Syu --noconfirm git python python-pip python-pyqt6 qt6-svg xcb-util-cursor python-pillow tailscale`.

Запуск **без root-прав** через **Termux:X11** та `proot-distro` (Debian).

#### 1. Встановіть застосунки на Android
Завантажте та встановіть із GitHub / F-Droid (версія з Google Play застаріла):
- **Termux**
- **Termux:X11**

#### 2. Налаштування Termux та встановлення Debian (без root)
Відкрийте **Termux** і виконайте:
```bash
pkg update && pkg upgrade -y
pkg install -y x11-repo
pkg install -y termux-x11-nightly proot-distro pulseaudio
proot-distro install debian
```

#### 3. Встановлення YuriUI усередині Debian
Увійдіть у контейнер зі спільним `/tmp`:
```bash
proot-distro login debian --shared-tmp
```
Усередині Debian встановіть залежності та клонуйте репозиторій:
```bash
apt update && apt upgrade -y
apt install -y git python3 python3-pip python3-pyqt6 python3-pyqt6.qtsvg python3-pyqt6.qtwebengine python3-pyqt6.qtmultimedia python3-pil
git clone https://github.com/Igor12joke/YuriUI-Repo.git
cd YuriUI-Repo
```

#### 4. Запуск YuriUI на екрані телефону
1. У першій вкладці Termux запустіть X11-сервер і відкрийте застосунок **Termux:X11**:
```bash
termux-x11 :0 &
```
2. Увійдіть у Debian та запустіть YuriUI:
```bash
proot-distro login debian --shared-tmp
export DISPLAY=:0
export QT_QPA_PLATFORM=xcb
export QTWEBENGINE_DISABLE_SANDBOX=1
cd YuriUI-Repo && python3 main.py
```

### Windows 11 (Доступно зараз — Підтверджена стабільна робота)

YuriUI протестовано та **стабільно працює на Windows 11**: коректно функціонують основний інтерфейс, WebEngine-застосунки, стек анімацій і консольний режим XMB (`--xmb` / `F10`).

#### 1. Встановіть Python 3.11+ та Git
Встановіть **Python 3.11 або 3.12 (64-bit)** із [python.org](https://www.python.org/downloads/windows/) (обов'язково позначте **Add python.exe to PATH**) або через `winget` у PowerShell:
```powershell
winget install Python.Python.3.12
winget install Git.Git
```

#### 2. Клонування та запуск (PowerShell)
```powershell
git clone https://github.com/Igor12joke/YuriUI-Repo.git
cd YuriUI-Repo
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

*(Для запуску одразу в консольному режимі XMB виконайте `python main.py --xmb` або натисніть `F10` усередині YuriUI.)*

### Інші платформи

| Платформа | Статус | Примітка |
| :--- | :--- | :--- |
| **Linux** | Готово | Див. інструкцію вище |
| **Termux (Non-Root, Android)** | Готово | Див. інструкцію вище (`Termux:X11` + `proot-distro`) |
| **Windows 11** | Готово (стабільно) | Протестовано, див. інструкцію вище (Python 3.11+) |
| **macOS** | Незабаром | Підтримка Apple Silicon та Intel через PyQt6 |
| **iOS** | Незабаром | У планах |
## Гарячі клавіші та жести

- **`X` / `Ч`** — закрити активну програму або шторку/недавні.
- **`Esc`** — заблокувати екран.
- **`+` / `-`** — гучність вище / нижче.
- **Нижня смуга жестів** — потягнути вгору для повернення додому; потягнути й утримати для відкриття **Недавніх**.
- **Статус-бар** — потягнути/натиснути на годинник для центру сповіщень, на батарею для шторки керування.

- **Налаштування QEMU (Linux та Windows)**: [Guides/Language/UK/QEMU.md](QEMU.md)

## Екстрене оновлення (Emergency Update)

Якщо після OTA-оновлення або ручних змін YuriUI не запускається, зависає чи не дає вийти:

1. **Примусово зупиніть YuriUI** (у терміналі натисніть `Ctrl + C` або в новій вкладці виконайте):
```bash
pkill -f main.py
```

2. **Скиньте файли до актуальної версії з GitHub (якщо встановлено через `git`):**
```bash
cd YuriUI-Repo && git fetch origin && git reset --hard origin/master
```

3. **Або завантажте `main.py` та `ota.json` напряму (в обхід кешу CDN):**
```bash
cd YuriUI-Repo
curl -L "https://raw.githubusercontent.com/Igor12joke/YuriUI-Repo/master/main.py?t=$(date +%s)" -o main.py
curl -L "https://raw.githubusercontent.com/Igor12joke/YuriUI-Repo/master/ota.json?t=$(date +%s)" -o ota.json
```

4. **Тимчасовий відкат на старий коміт (щоб перевірити попередню версію):**
```bash
git log --oneline -n 20
git checkout -f <ХЕШ_КОМІТУ>
# Повернутися назад до актуальної версії:
git checkout -f master
```
