# Zortrax M200 — Stock Mainboard Klipper Port

![Platform](https://img.shields.io/badge/MCU-STM32F103VCT6-blue)
![Firmware](https://img.shields.io/badge/Firmware-Klipper%20%2B%20Katapult-orange)
![Display](https://img.shields.io/badge/OLED-SSD1322%20256x64%20Native-green)
![Slicer](https://img.shields.io/badge/Slicer-OrcaSlicer%20Profiles-purple)
![License](https://img.shields.io/badge/License-GPL--3.0-lightgrey)

> **🇮🇹 Guida completa in Italiano:** [docs/GUIDA_IT.md](docs/GUIDA_IT.md)

Complete, production-tested **Klipper** conversion for the original **Zortrax M200** running on the **100% stock motherboard (Rev 5.2)** — no mainboard swap required.

This repository provides everything needed to bring a classic Zortrax M200 into a modern open-source Klipper workflow while preserving its native hardware features:

## Demo — Native OLED & Menu Running Klipper

> 🎥 **[Watch the SSD1322 OLED & Menu Demo Video](media/oled_menu_demo.mp4)** (`2.67 MB`, 720p MP4 — live printing status & rotary encoder menu on the stock Zortrax M200 screen)

---

## Key Features

- **Stock Mainboard Support (`Rev 5.2`):** Full verified pinout for the onboard `STM32F103VCT6`, `LV8729V` stepper drivers, `AD8495` thermocouple amplifier, `100k` bed NTC (`10 kΩ` pull-up), RGB case LEDs, fans, buzzer, and electrical contact bed probe.
- **Katapult Bootloader Over UART:** Flash once over SWD (using an ST-Link V2 or a Flipper Zero with `DAP Link`), then perform all future Klipper updates over UART without ever opening the printer again.
- **Native `SSD1322` 256×64 OLED Driver for Klipper:** Custom Python display driver (`ssd1322.py`) with 48×48 right-side status icons, rotary encoder navigation, buzzer feedback, and a complete Zortrax-inspired menu + live Klipper tuning (Babystepping Z, Speed/Flow %, Material Presets, 5-Patch Leveling, PID Tune).
- **Perforated Bed 5-Patch Leveling & Rotating Rosette Homing:**
  - Uses `[bed_tilt]` restricted strictly to the **5 metallic pads** (4 corners + center) so the nozzle never crashes into non-conductive perforated FR4 areas.
  - Custom `[homing_override]` rotates Z-homing across a **9-point rosette** around the center metallic patch (persisted across reboots via `[save_variables]`) to prevent localized wear or pitting of the center pad.
- **Tuned OrcaSlicer Profiles:** Ready-to-import machine, process (with thick Z-Suite-style solid Rafts tailored for the perforated plate), and filament profiles (`PLA`, `ABS`, `PETG`, `PA6`, `PA-CF`, `TPU`), including support for All-Metal high-temperature hotend upgrades (up to `350 °C` via the stock `AD8495` thermocouple interface).

---

## Architecture Overview

```mermaid
flowchart LR
    Host["Klipper Host (Mini PC / Raspberry Pi)"]
    Adapter["USB-TTL 3.3V Adapter (Isolated FT232RL / CP2102 / CH343)"]
    MCU["Stock Zortrax M200 Rev 5.2 (STM32F103VCT6 @ 72MHz)"]
    OLED["Stock SSD1322 256x64 OLED + Rotary Encoder + Buzzer"]
    Motion["4x LV8729V Drivers + AD8495 Hotend + Bed NTC + 5-Patch Probe"]

    Host <-->|"USB"| Adapter
    Adapter <-->|"UART 250000 baud (DEBUG Pin 3/4/7)"| MCU
    MCU -->|"Soft SPI2 + GPIO"| OLED
    MCU -->|"Step/Dir/PWM/ADC"| Motion
```

---

## Hardware Requirements

| Component | Details |
| :--- | :--- |
| **Printer** | Original Zortrax M200 (tested on **Rev 5.2** mainboard; Z leadscrew options included for v1/v2/v3/v4/v5) |
| **Klipper Host** | Any Linux SBC (Raspberry Pi / Orange Pi) or x86 Mini PC running Klipper + Moonraker + Mainsail/Fluidd |
| **SWD Programmer (one-time)** | **ST-Link V2** *or* **Flipper Zero** running the `DAP Link` app (3.3V native) |
| **Permanent UART Bridge** | **3.3V USB-to-TTL adapter** (`FT232RL`, `CP2102`, or `CH343` — ideally galvanically isolated with `ADuM3160` + `B0505S`) *or* direct 3.3V UART GPIO on a Raspberry Pi |
| **Connector** | 1× `8-pin 2.54 mm` male pin header (soldered onto the `DEBUG` pads) + `1×8` female Dupont housing for vibration-proof permanent wiring |

> [!CAUTION]
> **Irreversible Stock Bootloader Removal:** The factory `STM32F103` ships with Readout Protection (`RDP`) enabled. Unlocking the MCU via SWD triggers a hardware **mass erase**, permanently removing the proprietary Zortrax bootloader and factory data (serial number, life timer). You will not be able to revert to proprietary Z-Suite `.zcode` firmware on that board.

---

## Repository Structure

```text
zortrax-m200-klipper/
├── README.md                              # Project overview & quick start (English)
├── LICENSE                                # GPL-3.0 license
├── media/
│   └── oled_menu_demo.mp4                 # Live OLED & menu demo video (2.67 MB)
├── docs/
│   ├── HARDWARE_PINOUT.md                 # Full Rev 5.2 pinout, LV8729V microstepping, sensors & DEBUG header
│   ├── FLASHING_GUIDE.md                  # Ground-loop-safe SWD unlock, Katapult + Klipper build & UART flashing
│   └── GUIDA_IT.md                        # Complete Italian guide
├── klipper/
│   ├── config/
│   │   ├── printer.cfg                    # Complete Klipper config (5-patch bed_tilt + 9-point rosette homing)
│   │   └── zortrax_menu.cfg               # SSD1322 OLED 25x4 + 48x48 icon status screen & Zortrax-style menu
│   └── display_driver/
│       ├── ssd1322.py                     # Native Klipper SSD1322 256x64 4bpp OLED driver
│       └── install_ssd1322.sh             # One-line installer for Klipper's display module
└── slicer/
    └── orcaslicer/
        ├── README.md                      # OrcaSlicer import & Raft tuning notes
        ├── machine/                       # Zortrax M200 Klipper 0.4mm machine preset
        ├── process/                       # 0.20mm PLA/ABS/PA6 Raft & 0.15mm Quality Raft presets
        └── filament/                      # PLA, ABS, PETG, PA6, PA-CF, TPU presets
```

---

## Quick Start

1. **Solder the `DEBUG` header & verify ground continuity** — see [docs/HARDWARE_PINOUT.md](docs/HARDWARE_PINOUT.md).
2. **Compile Katapult (`8 KiB`, `USART1 PA10/PA9`, `250000` baud) and Klipper (`8 KiB bootloader`, `!PD14`)**, unlock `RDP`, and flash over SWD following the ground-loop safety checklist in [docs/FLASHING_GUIDE.md](docs/FLASHING_GUIDE.md).
3. **Connect the 3-wire 3.3V UART link** (`TX ↔ DEBUG Pin 4`, `RX ↔ DEBUG Pin 3`, `GND ↔ DEBUG Pin 7` — **never connect `3.3V`**).
4. **Install the native `SSD1322` OLED driver** on your Klipper host:
   ```bash
   bash klipper/display_driver/install_ssd1322.sh
   ```
5. **Copy `klipper/config/printer.cfg` and `klipper/config/zortrax_menu.cfg`** to your Klipper config directory (`~/printer_data/config/`), set your `[mcu] serial:` path and Z leadscrew `rotation_distance`, then restart Klipper.
6. **Run the first-boot safety checks** (`QUERY_ENDSTOPS`, `QUERY_PROBE`, `STEPPER_BUZZ`, `CHECK_PATCHES`, `PID_CALIBRATE`, `ZORTRAX_LEVEL_BED`) — detailed in [docs/FLASHING_GUIDE.md](docs/FLASHING_GUIDE.md).
7. **Import the OrcaSlicer presets** from [`slicer/orcaslicer/`](slicer/orcaslicer/README.md) and start printing!

---

## Tested Hardware Upgrade Notes

This configuration has been verified both with stock components and with an **All-Metal hotend (copper heater block + bimetallic Ti/Cu heatbreak)**:
- The stock `AD8495` thermocouple amplifier (`5 mV/°C` into a `3.3V` ADC) reads linearly well past `350 °C`.
- **Important:** For sustained printing above `290–300 °C`, keep an eye on the stock 20-pin extruder ribbon cable (or route dedicated silicone heater wires) and run `PID_CALIBRATE` at your target printing temperature.

---

## ⚠️ Safety & Liability Disclaimer

> [!CAUTION]
> **USE ENTIRELY AT YOUR OWN RISK.**
> Modifying 3D printer firmware, flashing microcontrollers, soldering onto live-capable electronics, and operating high-temperature heaters (up to `300–350 °C`) involve serious risks including **fire, electrical shock, short circuits, ground loops, permanent hardware damage ("bricking"), voided warranties, and personal injury**.
>
> All documentation, firmware configurations, Python drivers, and slicer profiles in this repository are provided **"AS IS"**, without warranty of any kind, express or implied. **In no event shall the author or contributors be held liable for any direct, indirect, incidental, or consequential damages, property damage, fire, or injury** resulting from the use or misuse of this project.
>
> Never leave a modified 3D printer unattended while heating or printing, verify every wiring connection with a multimeter before powering on, and always ensure thermal runaway protection (`[verify_heater]`) remains active.

---

## License

This project is released under the **GNU General Public License v3.0 (GPL-3.0)** — see the full text in [LICENSE](LICENSE) (including **Sections 15 & 16: Disclaimer of Warranty and Limitation of Liability**). You are free to use, modify, and redistribute it under the terms of GPL-3.0.
