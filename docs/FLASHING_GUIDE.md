# Flashing & Wiring Guide (Katapult + Klipper)

This guide covers safe electrical isolation, compiling **Katapult** and **Klipper**, unlocking the factory Readout Protection (`RDP`) over SWD (using either a **Flipper Zero** with `DAP Link` or an **ST-Link V2**), wiring a permanent UART bridge, and running the first-boot safety checklist.

---

## 1. Electrical Safety & Ground-Loop Prevention

Before connecting any programmer or USB adapter to a mains-powered 3D printer, follow these rules:

1. **Full Galvanic Isolation During SWD Flashing:**
   - Connect your programmer (Flipper Zero or ST-Link V2) to a **laptop running strictly on BATTERY (charger unplugged from AC mains)**. A battery-powered laptop is completely floating relative to mains Earth (`PE`), making a ground loop physically impossible.
   - Never connect a grounded desktop PC directly to a mains-powered printer without a USB galvanic isolator (`ADuM3160`).
2. **NEVER Connect the `3.3V` Pin While the Printer Is Powered by 24V:**
   - Leave `DEBUG Pin 1 (3.3V)` **completely disconnected**. Both the printer and the programmer/host already have their own 3.3V regulators; tying them together can damage either board.
3. **Wire Only with Power OFF:**
   - Never hot-plug Dupont wires onto the `DEBUG` header. Connect all wires with the printer powered OFF, verify continuity on `Pin 7 (GND)`, then power ON.
4. **Strict 3.3V Logic Only:**
   - Every signal on `DEBUG` (`SWD`, `NRST`, `TX`, `RX`) is **3.3V TTL**. Never use a 5V microcontroller or a 5V-mode USB-UART adapter.
5. **Permanent Klipper Host Power:**
   - Power your Klipper host with a **Class II (2-prong, unearthed) power supply**, OR power a Raspberry Pi from a **24V → 5V DC-DC buck converter** tied to the printer's own 24V PSU, OR use a **galvanically isolated USB-TTL adapter** (`ADuM3160` + `B0505S`).

---

## 2. Why Install Katapult Bootloader First?

Unlocking the `STM32F103` erases the proprietary Zortrax bootloader.
- Flashing **Katapult (`8 KiB`)** once at `0x08000000` over SWD lets you close the printer's bottom panel permanently.
- Every future Klipper firmware update is flashed directly over the **3-wire UART cable** from your Klipper host with a single command (`flashtool.py`).

---

## 3. Compile Katapult & Klipper on Your Klipper Host

### 3.1 Build Katapult (`katapult.bin`)
```bash
cd ~
git clone https://github.com/Arksine/katapult
cd ~/katapult
make menuconfig
```
Select:
- **Micro-controller Architecture:** `STMicroelectronics STM32`
- **Processor model:** `STM32F103`
- **Build Katapult deployment application:** `Do not build`
- **Clock Reference:** `8 MHz crystal`
- **Communication interface:** `Serial (on USART1 PA10/PA9)`
- **Application start offset:** `8KiB offset`
- **Baud rate for serial port:** `250000`

Build:
```bash
make clean && make
```
Output: `~/katapult/out/katapult.bin` (~3 KiB).

### 3.2 Build Klipper (`klipper.bin`)
```bash
cd ~/klipper
make menuconfig
```
Select:
- **Enable extra low-level configuration options:** `[x]`
- **Micro-controller Architecture:** `STMicroelectronics STM32`
- **Processor model:** `STM32F103`
- **Bootloader offset:** `8KiB bootloader`
- **Clock Reference:** `8 MHz crystal`
- **Communication interface:** `Serial (on USART1 PA10/PA9)`
- **Baud rate for serial port:** `250000`
- **GPIO pins to set at micro-controller startup:** `!PD14` *(keeps stepper drivers disabled until Klipper connects)*

Build:
```bash
make clean && make
```
Output: `~/klipper/out/klipper.bin` (~40 KiB).

---

## 4. Unlock `RDP` & Flash Over SWD (Flipper Zero `DAP Link` or ST-Link V2)

### 4.1 SWD Wiring (4 wires — Printer OFF, `Pin 1 / 3.3V` EMPTY)

| Programmer Signal | Flipper Zero (`DAP Link`, `SWC/SIO` mode) | Zortrax M200 `DEBUG` |
| :--- | :--- | :--- |
| **`GND`** | Pin 8 or Pin 11 (`GND`) | **Pin 7 (`GND`)** |
| **`SWCLK`** | Pin 10 (`SWC`) | **Pin 5 (`PA14`)** |
| **`SWDIO`** | Pin 12 (`SIO`) | **Pin 6 (`PA13`)** |
| **`NRST`** | Pin 4 (`A4 / RST`) | **Pin 8 (`NRST`)** |

*(Always confirm the exact pin mapping in `DAP Link → Config → Help / Pinout` on your Flipper Zero screen.)*

### 4.2 Unlock Flash (`RDP` Mass Erase)

Power ON the Zortrax M200, connect your programmer to your **battery-powered laptop**, and run OpenOCD:

- **For Flipper Zero (`DAP Link` / CMSIS-DAP):** use `-f interface/cmsis-dap.cfg`
- **For ST-Link V2:** use `-f interface/stlink.cfg`

```bash
openocd -f interface/cmsis-dap.cfg -f target/stm32f1x.cfg \
  -c "reset_config srst_only connect_assert_srst" \
  -c "init" \
  -c "reset halt" \
  -c "stm32f1x unlock 0" \
  -c "reset run" \
  -c "exit"
```

Expected output: `stm32x unlocked. INFO: a reset or power cycle is required for the new settings to take effect.`

### 4.3 Mandatory Power Cycle
1. **Turn OFF the Zortrax M200** power switch and wait **5 seconds**.
2. **Turn ON the Zortrax M200** again (this loads the unlocked Option Bytes).

### 4.4 Flash Katapult (`0x08000000`) & Klipper (`0x08002000`)
```bash
openocd -f interface/cmsis-dap.cfg -f target/stm32f1x.cfg \
  -c "reset_config srst_only connect_assert_srst" \
  -c "init" \
  -c "reset halt" \
  -c "flash write_image erase katapult.bin 0x08000000" \
  -c "verify_image katapult.bin 0x08000000" \
  -c "flash write_image erase klipper.bin 0x08002000" \
  -c "verify_image klipper.bin 0x08002000" \
  -c "reset run" \
  -c "exit"
```
Once both images report `verified`, **power OFF the printer and remove the 4 SWD wires** — you will never need SWD again!

---

## 5. Permanent UART Connection & Reliable Wiring

### Recommended USB-to-TTL Adapters (3.3V Logic)
- **Best (Isolated):** Isolated USB-to-TTL (`FT232RL` or `CP2102` with `ADuM3160` + `B0505S` galvanic isolation).
- **Budget:** Standard `CP2102`, `FT232RL` (set to **3.3V**), or `CH343` module. Avoid cheap `PL2303` clones (unreliable at `250000` baud).
- **Mechanical Tip:** Place the USB-TTL adapter **inside the bottom electronics bay** with short (5–10 cm) wires crimped into a **single `1×8` female Dupont housing** plugged across the entire `DEBUG` header so vibrations can never loosen it, and route a shielded USB cable out the rear frame to your Klipper host.

### 3-Wire UART Pinout (`Pin 1 / 3.3V` EMPTY!)

| USB-TTL Adapter (3.3V) / RPi GPIO | ↔ | Zortrax M200 `DEBUG` |
| :--- | :---: | :--- |
| **`RX`** | ← | **Pin 3 (`PA9 / MCU TX`)** |
| **`TX`** | → | **Pin 4 (`PA10 / MCU RX`)** |
| **`GND`** | ↔ | **Pin 7 (`GND`)** |

Find the serial ID on your Klipper host:
```bash
ls -la /dev/serial/by-id/
```
Paste that path into `[mcu] serial:` in `printer.cfg`.

### Future Klipper Updates Over UART (No SWD Needed)
```bash
sudo systemctl stop klipper
python3 ~/katapult/scripts/flashtool.py -r -d /dev/serial/by-id/<YOUR_ADAPTER> -b 250000 -f ~/klipper/out/klipper.bin
sudo systemctl start klipper
```

---

## 6. Install the Native `SSD1322` OLED Driver

On your Klipper host:
```bash
bash klipper/display_driver/install_ssd1322.sh
```
This copies `ssd1322.py` into `~/klipper/klippy/extras/display/` and registers `'ssd1322'` in `display.py`, then copy `klipper/config/printer.cfg` and `klipper/config/zortrax_menu.cfg` into `~/printer_data/config/` and restart Klipper.

---

## 7. First-Boot Safety & Calibration Checklist

Keep a hand near the power switch on first startup and verify in order:

1. **Idle Temperatures:** Both `Extruder` (`AD8495`) and `Heater Bed` (`100k NTC`, `10k` pull-up) must read ambient room temperature (~18–25 °C).
2. **Endstops & Contact Probe:**
   - Run `QUERY_ENDSTOPS` and `QUERY_PROBE` → all must read `open`.
   - Manually press X and Y endstops → `TRIGGERED`.
   - Bridge the nozzle tip to a metal bed patch with tweezers and run `QUERY_PROBE` → `TRIGGERED`.
3. **Motor Direction (`STEPPER_BUZZ`):** Run `STEPPER_BUZZ` on `stepper_x`, `stepper_y`, `stepper_z`, and `extruder`.
4. **X/Y Homing & 5-Patch Alignment:**
   - Run `G28 X`, then `G28 Y`.
   - Lower the bed by hand ~3 cm, run `CHECK_PATCHES`, and verify the nozzle centers cleanly over all 5 metallic patches (`(15,15)`, `(185,15)`, `(185,185)`, `(15,185)`, `(100,100)`). Adjust `[bed_tilt]` and `cx`/`cy` in `[homing_override]` if needed.
5. **First `G28 Z`:** Heat the nozzle to `175 °C` (or clean the tip with a brass brush so electrical contact is clean!), then run `G28 Z`. Confirm the bed moves UP and stops cleanly on the center patch.
6. **PID & Bed Leveling:**
   ```gcode
   PID_CALIBRATE HEATER=extruder TARGET=250
   PID_CALIBRATE HEATER=heater_bed TARGET=80
   SAVE_CONFIG
   ```
   Then run `ZORTRAX_LEVEL_BED` + `SAVE_CONFIG` and calibrate extruder `rotation_distance` (100 mm extrusion test).
