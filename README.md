# ⚡ Mjolnir Flasher

[![GitHub Release](https://img.shields.io/github/v/release/nubikfifa-source/mjolnir?style=for-the-badge&logo=github)](https://github.com/nubikfifa-source/mjolnir/releases)
[![Platforms](https://img.shields.io/badge/Platforms-macOS%20%7C%20Linux%20%7C%20Windows-blue?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/nubikfifa-source/mjolnir/releases)
[![Python](https://img.shields.io/badge/Python-3.10+-yellow?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

**Mjolnir Flasher** — современная кроссплатформенная альтернатива Samsung Odin с открытым исходным кодом для режима Download Mode (Loke Protocol). Построен на движке Heimdall, но с человеческим интерфейсом, умной распаковкой архивов и защитой от кирпича.

---

## ✨ Что есть в Mjolnir, чего нет в Odin

| Возможность | Odin | Mjolnir |
|---|---|---|
| Нативная работа на macOS (Intel + Apple Silicon) | ❌ | ✅ |
| Авто-выгрузка конфликтующих kext и снятие карантина | ❌ | ✅ |
| Авто-распаковка `.tar.md5` / `.lz4` / `.zip` | ⚠️ частично | ✅ |
| Проверка MD5 для `.tar.md5` перед распаковкой | ❌ | ✅ |
| Дамп PIT-таблицы с устройства (`Save PIT`) | ❌ | ✅ |
| Защита от кирпича (pre-flight: дубликаты, опасные разделы, Re-Partition) | ❌ | ✅ |
| Живой прогресс-бар по разделам + скорость | ❌ | ✅ |
| Динамическая очередь разделов (не только BL/AP/CP/CSC) | ❌ | ✅ |
| CLI-режим (`mjolnir strike --boot boot.img`) | ❌ | ✅ |
| Система плагинов (`plugins/`) | ❌ | ✅ |
| Темы, языки (ru/en/ja/zh), кастомизация | ❌ | ✅ |

---

## 🖼 Интерфейс

```
┌─────────────────────────────────────────────────────────────┐
│ ⚡ Mjolnir 0.5.2                      ℹ️  ⚙️  💾 (plugins)  │
├─────────────────────────────────────────────────────────────┤
│  kext: clean                      [Выгрузить kext и снять…] │
├─────────────────────────────────────────────────────────────┤
│  ◉ OFFLINE  [████████████░░░░░░░░]  BOOT  42% 1.2 MB/s     │
├─────────────────────────────────────────────────────────────┤
│  [Прошивка]  [Журнал]                                       │
│                                                             │
│  ┌─ Загрузчики архивов BL/AP/CP/CSC + PIT ───────────────┐ │
│  │ BL  [________________________] 📁                      │ │
│  │ AP  [________________________] 📁                      │ │
│  │ CP  [________________________] 📁                      │ │
│  │ CSC [________________________] 📁                      │ │
│  │ PIT [________________________] 📁  [Save PIT]          │ │
│  │ ☐ Re-Partition  post: [reboot ▼]  [vbmeta_disabled]   │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                             │
│  ┌─ Очередь разделов ────────────────────────────────────┐ │
│  │ ☑ [boot.img] 📁 [BOOT ▼] ❌                           │ │
│  │ ☑ [recovery.img] 📁 [RECOVERY ▼] ❌                   │ │
│  └────────────────────────────────────────────────────────┘ │
│  [➕ Слот]  [📦 Добавить файлы]                             │
│                                                             │
│  [⚡ STRIKE]  [⛔ KILL]                                     │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 Установка и запуск

### macOS (Intel & Apple Silicon)

1. Скачай `Mjolnir-macos-intel.zip` или `Mjolnir-macos-arm64.zip` из [Releases](https://github.com/nubikfifa-source/mjolnir/releases).
2. Распакуй и сними карантин:
   ```bash
   xattr -cr Mjolnir-macos-arm64
   ```
3. Запусти двойным кликом — при первом запуске macOS попросит подтвердить запуск от администратора (это нужно для доступа к USB в Download Mode).
4. Если в логе появится `kext conflict: com.apple.driver.AppleUSBCDC` — нажми кнопку **«Выгрузить kext и снять карантин»** в верхней панели.

### Linux

1. Скачай `Mjolnir-linux-x64.zip`, распакуй, сделай исполняемым:
   ```bash
   chmod +x Mjolnir-linux-x64
   ```
2. Добавь udev-правило для VID `04e8` (Samsung):
   ```bash
   echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="04e8", MODE="0666"' | sudo tee /etc/udev/rules.d/99-mjolnir.rules
   sudo udevadm control --reload-rules && sudo udevadm trigger
   ```
3. Запусти: `./Mjolnir-linux-x64` (или через `sudo` если права не подхватились).

### Windows

1. Скачай `Mjolnir-windows-x64.zip`, распакуй, запусти `Mjolnir-windows-x64.exe`.
2. Установи драйвер WinUSB/libusbK через [Zadig](https://zadig.akeo.ie/) для устройства с VID `04E8` в Download Mode.
3. Кнопка **«Device Manager»** в интерфейсе откроет диспетчер устройств для проверки.

---

## 💻 CLI-режим

Mjolnir работает не только как GUI, но и как консольная утилита:

```bash
# Прошивка boot + vbmeta без перезагрузки
./Mjolnir strike --boot boot.img --vbmeta vbmeta_disabled.img --no-reboot

# С PIT-таблицей и Re-Partition
./Mjolnir strike --pit device.pit --repartition --boot boot.img --recovery recovery.img

# Дамп PIT с устройства
./Mjolnir pit device.pit

# Генерация vbmeta_disabled.img
./Mjolnir vbmeta vbmeta_disabled.img

# ADB Sideload ZIP
./Mjolnir sideload magisk.zip

# Версия
./Mjolnir version
```

Поддерживаются все разделы: `--boot`, `--recovery`, `--vbmeta`, `--vbmeta_system`, `--system`, `--super`, `--vendor`, `--userdata`, `--modem`, `--cache`, `--dtbo`, `--sboot`, `--param`, `--up_param`, `--optics`, `--prism`, `--bl`, `--ap`, `--cp`, `--csc`, `--pit`.

Также можно передавать пары через `--part`:
```bash
./Mjolnir strike --part BOOT=boot.img --part RECOVERY=recovery.img
```

---

## 🧩 Плагины

Плагины лежат в папке `~/.config/mjolnir/plugins` (Linux/macOS) или `%APPDATA%\mjolnir\plugins` (Windows). Каждый плагин — это `.py` файл с одной или несколькими хук-функциями:

```python
# plugins/my_plugin.py
NAME = 'my cool plugin'

def on_startup(app):
    app.log('plugin loaded', 'ok')
    app.add_hdr('🔧', lambda: app.log('clicked', 'c'))

def on_flash_start(app, cmd):
    app.log('flash started: ' + ' '.join(cmd), 'c')

def on_flash_done(app, rc):
    app.log('flash finished rc=' + str(rc), 'ok' if rc == 0 else 'warn')

def on_log(app, msg, tag):
    pass  # перехват всех логов
```

Встроенные плагины:
- **sha256_guard.py** — выводит хеш каждого прошиваемого файла перед стартом.
- **log_export.py** — добавляет кнопку 💾 в шапку для экспорта журнала в файл.

Отключить плагин можно через ⚙️ → plugins → enable/disable (без удаления файла).

---

## 🎨 Темы

Шесть встроенных тем: **Storm Blue**, **Bifrost Neon**, **Vault Amber**, **Matrix Green**, **Crimson Rain**, **Paper Light**. В настройках можно переопределить акцентный цвет через color picker, выбрать шрифт (Consolas / JetBrains Mono / Segoe UI / Monaco / Noto Sans), размер, плотность интерфейса и радиус скругления кнопок.

---

## 🌐 Языки

Интерфейс автоматически определяет системный язык и переключается на один из четырёх: 🇷🇺 Русский, 🇬🇧 English, 🇯🇵 日本語, 🇨🇳 中文. Переключатель находится в ⚙️ → Language.

---

## 🛡 Pre-flight защита от кирпича

Перед нажатием **⚡ STRIKE** Mjolnir проверяет:
- Все файлы существуют и имеют ненулевой размер.
- Нет дубликатов разделов в очереди (два файла в один раздел = кирпич).
- Если включён **Re-Partition** — обязательно наличие `.pit` файла.
- Если в очереди есть опасные загрузочные разделы (`SBOOT`, `BL1`, `BL2`, `PARAM`, `UP_PARAM`) или активен Re-Partition — выводится отдельное окно подтверждения с предупреждением.

---

## 📦 Сборка из исходников

```bash
git clone https://github.com/nubikfifa-source/mjolnir.git
cd mjolnir
python3 -m pip install pyinstaller lz4 pillow
python3 -m PyInstaller --onefile mjolnir.py
```

Бинарник `heimdall` должен лежать рядом с `mjolnir.py` (или в системе в PATH).

---

## 📄 Лицензия

MIT License. Copyright (c) 2026 nubikfifa.

Проект не аффилирован с Samsung Electronics. Все товарные знаки принадлежат их владельцам.
