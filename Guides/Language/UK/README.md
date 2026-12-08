# YuriUI OS V3 — Посібник (Українська)

[<- Назад до README](../../../README.md) | [English](../EN/README.md) | [Русский](../RU/README.md)

**YuriUI OS V3** — кастомна інтерактивна мобільна оболонка на **Python + PyQt6** із підтримкою нативних `.ypkg`-застосунків, ізольованою файловою системою **YFS**, магазином **YuriStore** та вбудованим стримінгом віртуальних машин **QEMU**.

Репозиторій: [Igor12joke/YuriUI-Repo](https://github.com/Igor12joke/YuriUI-Repo)

## Основні можливості

* **Три стилі скла (`Liquid Glass` / `Frozen Glass` / `Soft Glass`)**: живе розмиття шпалер, спекулярні відблиски (Highlights) та світіння (Glow) у шторці керування, центрі сповіщень і доку.
* **60-FPS анімації та iOS-стек Недавніх**: плавне відкриття/згортання з іконок із перехопленням на льоту, налаштування швидкості (`1X | 2X | 3X`), розміру іконок (`50% | 100% | 150%`) і сітки (`4X5 | 4X6 | 5X6`), карусель недавніх зі свайпом.
* **YFS (Yuri File System)**: ізольований простір `yuriui_data/YFS/` (`Documents`, `Downloads`, `Music`, `Pictures`, `System`), єдиний для Файлів, Термінала, Браузера й Музики.
* **YuriStore (18 `.ypkg` програм) + OTA**: вбудований магазин з автооновленнями (включно з **QEMU Headless**, **Музикою**, **Камерою**, **Терміналом**, **Yandere 3D**, **BytesFree** тощо).
* **YuriPay**: вбудований гаманець із валютою `YP`, переказами, промокодами та захистом балансу.

## Встановлення

### Linux (Доступно зараз)

#### 1. Системні залежності

**Arch Linux / EndeavourOS / Manjaro:**
```bash
sudo pacman -S --needed git python python-pip python-pyqt6 python-pyqt6-webengine python-pyqt6-multimedia python-pillow
```

*(Опційно, для програми **QEMU** у YuriStore):*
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

### Інші платформи

| Платформа | Статус | Примітка |
| :--- | :--- | :--- |
| **Termux (Non-Root, Android)** | Незабаром | Запуск без root через `Termux:X11` + `proot-distro` |
| **Windows** | Незабаром | Нативний інсталятор / запуск через Python 3.11+ |
| **macOS** | Незабаром | Підтримка Apple Silicon та Intel через PyQt6 |
| **iOS** | Незабаром | У планах |

## Гарячі клавіші та жести

* **`X` / `Ч`** — закрити активну програму або шторку/недавні.
* **`Esc`** — заблокувати екран.
* **`+` / `-`** — гучність вище / нижче.
* **Нижня смуга жестів** — потягнути вгору для повернення додому; потягнути й утримати для відкриття **Недавніх**.
* **Статус-бар** — потягнути/натиснути на годинник для центру сповіщень, на батарею для шторки керування.
