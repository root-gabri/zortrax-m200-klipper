# Zortrax M200 (Rev 5.2) — Hardware & Pinout Reference

This document summarizes the verified hardware specifications and STM32 pin assignments of the stock **Zortrax M200 Rev 5.2** motherboard.

---

## Core Electronics

| Subsystem | Component / Specification | Notes |
| :--- | :--- | :--- |
| **MCU** | `STM32F103VCT6` (LQFP100, 256 KiB Flash, 48 KiB RAM) | External **8 MHz** HSE crystal (`Y1`), PLL ×9 = **72 MHz** |
| **Stepper Drivers** | 4× `LV8729V` (`0.200 Ω` sense resistors, manual Vref pots) | Shared **`MOT_EN` (`PD14`) is ACTIVE-HIGH** (`enable_pin: PD14`) |
| **Hotend Sensor** | `AD8495ARMZ` Type-K thermocouple amplifier | `5 mV/°C` into `3.3V` ADC (`PB1`), linear past `350 °C` |
| **Heatbed Sensor** | `100 kΩ` NTC (`NTCS0603E3104`, Beta `3950 K`) | **10 kΩ pull-up resistor** (`pullup_resistor: 10000`) on `PB0` |
| **Heater MOSFETs** | 2× `STB120NF10` | `PC8` (Hotend PWM), `PC9` (Heatbed PWM) |
| **Display Panel** | `SSD1322` 256×64 4bpp monochrome OLED (3.12") | Software SPI2 (`PB12..PB15`, `PE10` RST, `PE9` PWR) + Rotary Encoder + Buzzer |
| **Bed Leveling Probe** | Electrical nozzle-to-metal-pad contact (`PC7`) | Active-LOW (`^!PC7`) across the 5 metallic patches on the perforated plate |
| **Host Interface** | `USART1` (`PA9` TX, `PA10` RX) @ `250000` baud | Exposed on the unpopulated 8-pin `DEBUG` header (onboard `USB` footprint is unpopulated) |

---

## `DEBUG` Header Pinout (8-pin, 2.54 mm pitch)

Located beside the `STM32F103` MCU. **Pin 1** has a **square pad** labeled `3.3V` on the PCB silkscreen.

| Pin | Pad Shape | STM32 Signal | Function | SWD Flashing | Permanent Klipper UART |
| :---: | :---: | :--- | :--- | :--- | :--- |
| **1** | **Square (`3.3V`)** | `3V3` | Onboard 3.3V rail | **Leave disconnected** | **Leave disconnected** |
| **2** | Round | `NC` / `BOOT0` | Unused | Leave disconnected | Leave disconnected |
| **3** | Round | `PA9` (`USART1_TX`) | **MCU TX** | Leave disconnected | **Connect to Host/Adapter `RX`** |
| **4** | Round | `PA10` (`USART1_RX`) | **MCU RX** | Leave disconnected | **Connect to Host/Adapter `TX`** |
| **5** | Round | `PA14` (`SWCLK`) | SWD Clock (`TCK`) | **Connect to `SWCLK`** | Leave disconnected |
| **6** | Round | `PA13` (`SWDIO`) | SWD Data (`TMS`) | **Connect to `SWDIO`** | Leave disconnected |
| **7** | Round | `GND` | Common Ground | **Connect to `GND`** | **Connect to Host/Adapter `GND`** |
| **8** | Round | `NRST` | Hardware Reset | **Connect to `NRST`** | Leave disconnected |

> **Multimeter Verification (Power OFF):** Check continuity between the negative (`-`) terminal of `DC IN 24V` and **Pin 7 (`GND`)** — it must beep (`~0 Ω`). Check adjacent pins after soldering to confirm no solder bridges.

---

## Complete STM32 Pin Map

### Stepper Motors (`LV8729V`)

| Axis | `step_pin` | `dir_pin` | `enable_pin` | Microstep Pins (`MS1, MS2, MS3`) | Verified Mode | `rotation_distance` |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **X** | `PB3` | `!PD9` | `PD14` (Active HIGH) | `PB10, PB11, PD8` | `128` | `40` (20T GT2 pulley) |
| **Y** | `PB4` | `PD13` | `PD14` (Active HIGH) | `PD10, PD11, PD12` | `128` | `40` (20T GT2 pulley) |
| **Z** | `PB7` | `!PC12` | `PD14` (Active HIGH) | `PA15, PC10, PC11` | `16` | `4` (v1/v3/v4) · `4.0455` (v2) · `8` (v5) |
| **E** | `PA0` | `PD0` | `PD14` (Active HIGH) | Hardwired `128` | `128` | `26.6667` (calibrate with 100 mm test) |

### Endstops & Probe

| Signal | STM32 Pin | Klipper Syntax | Notes |
| :--- | :---: | :---: | :--- |
| **X Min Endstop** | `PE12` | `^!PE12` | Mechanical switch, active-LOW |
| **Y Min Endstop** | `PC6` | `^!PC6` | Mechanical switch, active-LOW |
| **Z Contact Probe** | `PC7` | `^!PC7` | Electrical contact between nozzle and the 5 metal bed pads |

### Heaters, Sensors, Fans & Case Lighting

| Function | STM32 Pin | Klipper Config Notes |
| :--- | :---: | :--- |
| **Hotend Heater** | `PC8` | `[extruder] heater_pin: PC8` |
| **Hotend Temp** | `PB1` | `sensor_type: AD8495`, `adc_voltage: 3.3` |
| **Heatbed Heater** | `PC9` | `[heater_bed] heater_pin: PC9` |
| **Heatbed Temp** | `PB0` | `100k NTC Beta 3950`, **`pullup_resistor: 10000`** |
| **Part Cooling Fan** | `PE13` | `[fan] pin: PE13` |
| **Hotend Heatsink Fan** | `PE14` | `[heater_fan hotend_fan] pin: PE14` |
| **RGB Case Light** | `PD7` (R), `PB5` (G), `PD6` (B) | `[led case_light]` |

### OLED Display (`SSD1322`), Rotary Encoder & Buzzer

| Function | STM32 Pin | Notes |
| :--- | :---: | :--- |
| **OLED CS** | `PB12` | SPI2 Chip Select |
| **OLED SCK** | `PB13` | Software SPI Clock |
| **OLED DC (A0)** | `PB14` | Data / Command (shares hardware `SPI2_MISO`, hence Software SPI is required) |
| **OLED MOSI** | `PB15` | Software SPI Data |
| **OLED Reset** | `PE10` | Active-LOW reset |
| **OLED Power** | `PE9` | Must be driven **HIGH** to power the OLED panel |
| **Encoder A / B** | `PE8`, `PE7` | `encoder_pins: ^PE8, ^PE7` (clockwise = scroll down) |
| **Encoder Click** | `PC5` | `click_pin: ^!PC5` |
| **Buzzer** | `PC4` | `[output_pin beeper] pin: PC4` |
