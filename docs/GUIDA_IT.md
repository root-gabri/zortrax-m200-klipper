# Guida Completa in Italiano — Klipper su Zortrax M200 (Scheda Madre Originale Rev 5.2)

Questa guida descrive passo-passo tutto il processo per convertire una **Zortrax M200 originale** a **Klipper + Katapult** mantenendo la **scheda madre di fabbrica (Rev 5.2)**, lo **schermo OLED `SSD1322` 256×64 originale** con encoder e buzzer, e il **livellamento a contatto sulle 5 patch metalliche** del piatto microforato.

---

## 1. Cosa serve

* **Stampante:** Zortrax M200 originale (testata su scheda madre **Rev 5.2** con `STM32F103VCT6`, `LV8729V`, `AD8495`, `NTCS0603`).
* **Host Klipper:** Mini PC Linux oppure Raspberry Pi / Orange Pi con Klipper + Moonraker + Mainsail/Fluidd.
* **Programmatore SWD (serve una sola volta):** **Flipper Zero** con app `DAP Link` *oppure* un **ST-Link V2**.
* **Adattatore UART definitivo (3.3V):** modulo **USB-TTL a 3.3V** (`FT232RL`, `CP2102` o `CH343` — consigliatissima la versione con **isolamento galvanico `ADuM3160` + `B0505S`** per proteggere per sempre PC e stampante).
* **Connettore:** 1× pin header maschio da **8 pin (passo 2.54 mm)** da saldare sui fori `DEBUG` + 1× guscio femmina **Dupont 1×8** per un cablaggio definitivo antivibrazione.

> [!CAUTION]
> **ESCLUSIONE DI RESPONSABILITÀ E SICUREZZA (USA A TUO ESCLUSIVO RISCHIO):**
> Modificare firmware, sbloccare microcontrollori via SWD, saldare su schede elettroniche e gestire riscaldatori fino a `300–350 °C` comporta rischi reali di **incendio, folgorazione, cortocircuiti, loop di massa, danni permanenti alla scheda madre, decadenza della garanzia e lesioni personali**.
> Tutto il materiale di questa repository è fornito **"COSÌ COM'È" (AS IS)** senza alcuna garanzia: l'autore **declina ogni responsabilità** per eventuali danni a cose, persone o stampanti derivanti dall'uso o dall'errata applicazione di questa guida. Non lasciare mai una stampante modificata incustodita durante il riscaldamento o la stampa.

> [!CAUTION]
> **Operazione irreversibile sul bootloader Zortrax:** l'`STM32F103` esce di fabbrica con la protezione di lettura (`RDP`) attiva. Lo sblocco via SWD esegue un **mass erase** hardware che cancella il bootloader proprietario Zortrax (non sarà più possibile caricare firmware `.zcode` ufficiali Z-Suite su quella scheda).

---

## 2. Sicurezza Elettrica — Come evitare loop di massa

1. **Durante il flash via SWD:** collega il Flipper Zero (o ST-Link V2) a un **portatile alimentato SOLO A BATTERIA** (caricabatterie staccato dalla 230V). In questo modo il PC è completamente isolato da terra e un loop di massa è fisicamente impossibile.
2. **MAI collegare il pin `3.3V` (`DEBUG Pin 1`):** mentre la Zortrax è alimentata dal suo 24V, lascia **sempre vuoto** il Pin 1 (`3.3V`).
3. **Cablaggio sempre a stampante SPENTA:** mai fare hot-plug sui pin `DEBUG`. Collega i fili a stampante spenta, verifica `GND` col multimetro, poi accendi.
4. **Solo logica a 3.3V:** non usare mai schede o adattatori a 5V sui pin della Zortrax.
5. **Collegamento definitivo al Mini PC / Raspberry Pi:** usa un adattatore USB-TTL **isolato**, oppure un alimentatore di Classe II (spina a 2 poli senza terra), oppure alimenta il Raspberry Pi con un modulo buck `24V → 5V` preso dallo stesso alimentatore 24V della Zortrax.

---

## 3. Pinout del Connettore `DEBUG` (Rev 5.2)

Il connettore `DEBUG` è la fila da 8 fori passanti vicino al chip quadrato `STM32F103`. Il **Pin 1** è il **foro quadrato** con la scritta **`3.3V`** sul PCB:

| Pin | Pad | Segnale STM32 | Uso in Flash SWD | Uso definitivo Klipper UART |
| :---: | :---: | :--- | :--- | :--- |
| **1** | Quadrato (`3.3V`) | `3V3` | **VUOTO!** | **VUOTO!** |
| **2** | Tondo | `NC` | Vuoto | Vuoto |
| **3** | Tondo | `PA9` (`TX` STM32) | Vuoto | **→ `RX` adattatore USB-TTL** |
| **4** | Tondo | `PA10` (`RX` STM32) | Vuoto | **→ `TX` adattatore USB-TTL** |
| **5** | Tondo | `PA14` (`SWCLK`) | **→ `SWCLK` (Pin 10 Flipper)** | Vuoto |
| **6** | Tondo | `PA13` (`SWDIO`) | **→ `SWDIO` (Pin 12 Flipper)** | Vuoto |
| **7** | Tondo | `GND` | **→ `GND` (Pin 8/11 Flipper)** | **→ `GND` adattatore USB-TTL** |
| **8** | Tondo | `NRST` | **→ `NRST` (Pin 4 `A4` Flipper)** | Vuoto |

*(Dopo aver saldato il pin header 1×8, verifica col multimetro a stampante spenta che il **Pin 7** suoni in continuità col polo `-` del morsetto `DC IN 24V` e che non ci siano corti tra pin adiacenti.)*

---

## 4. Compilazione di Katapult e Klipper

### Katapult (`8 KiB` — bootloader UART per aggiornamenti futuri senza riaprire la stampante)
```bash
cd ~ && git clone https://github.com/Arksine/katapult && cd ~/katapult
make menuconfig
```
- **Micro-controller Architecture:** `STMicroelectronics STM32`
- **Processor model:** `STM32F103`
- **Clock Reference:** `8 MHz crystal`
- **Communication interface:** `Serial (on USART1 PA10/PA9)`
- **Application start offset:** `8KiB offset`
- **Baud rate:** `250000`
```bash
make clean && make
```

### Klipper
```bash
cd ~/klipper
make menuconfig
```
- **Enable extra low-level configuration options:** `[x]`
- **Micro-controller Architecture:** `STMicroelectronics STM32`
- **Processor model:** `STM32F103`
- **Bootloader offset:** `8KiB bootloader`
- **Clock Reference:** `8 MHz crystal`
- **Communication interface:** `Serial (on USART1 PA10/PA9)`
- **Baud rate:** `250000`
- **GPIO pins to set at micro-controller startup:** `!PD14` *(spegne i motori all'avvio finché Klipper non si connette)*
```bash
make clean && make
```

---

## 5. Sblocco `RDP` e Flash con OpenOCD + Flipper Zero (`DAP Link`)

1. Apri **`Apps → GPIO → DAP Link`** sul Flipper Zero (modalità `SWC/SIO`).
2. A **Zortrax spenta**, collega i 4 fili SWD (`GND`, `SWCLK`, `SWDIO`, `NRST` — **senza `3.3V`**).
3. Accendi la Zortrax e collega il Flipper al **portatile a batteria**.
4. **Sblocco `RDP`:**
   ```bash
   openocd -f interface/cmsis-dap.cfg -f target/stm32f1x.cfg \
     -c "reset_config srst_only connect_assert_srst" \
     -c "init; reset halt; stm32f1x unlock 0; reset run; exit"
   ```
5. **SPEGNI la Zortrax per 5 secondi e RIACCENDILA** *(obbligatorio per applicare lo sblocco!)*.
6. **Flash di Katapult (`0x08000000`) + Klipper (`0x08002000`):**
   ```bash
   openocd -f interface/cmsis-dap.cfg -f target/stm32f1x.cfg \
     -c "reset_config srst_only connect_assert_srst" \
     -c "init; reset halt" \
     -c "flash write_image erase katapult.bin 0x08000000" \
     -c "verify_image katapult.bin 0x08000000" \
     -c "flash write_image erase klipper.bin 0x08002000" \
     -c "verify_image klipper.bin 0x08002000" \
     -c "reset run; exit"
   ```
7. Spegni la stampante e stacca i fili SWD: da ora in poi si usa **solo la seriale UART a 3 fili** (`Pin 3`, `Pin 4`, `Pin 7`).

---

## 6. Installazione Driver OLED `SSD1322` e Configurazione Klipper

1. Installa il driver nativo `ssd1322.py` sul tuo host Klipper:
   ```bash
   bash klipper/display_driver/install_ssd1322.sh
   ```
2. Copia `klipper/config/printer.cfg` e `klipper/config/zortrax_menu.cfg` in `~/printer_data/config/`.
3. Imposta la tua porta seriale reale in `[mcu] serial:` (ricavata con `ls /dev/serial/by-id/*`) e verifica la vite Z in `[stepper_z]` (`4` per M200 v1/v3/v4, `4.0455` per v2, `8` per v5).
4. Riavvia Klipper: lo schermo OLED originale `256×64` si accenderà con schermata principale, icone grandi 48×48 a destra e menu completo controllabile da encoder!

### Funzionalità chiave incluse
* **Homing Z con rosa rotante di 9 punti (`[homing_override]`):** ad ogni `G28 Z` l'ugello tasta un punto diverso dentro la patch metallica centrale salvando l'indice su `variables.cfg`, così non usura mai sempre lo stesso millimetro.
* **Livellamento sulle sole 5 patch metalliche (`[bed_tilt]` + `ZORTRAX_LEVEL_BED`):** scalda l'ugello a `175 °C` per avere contatto elettrico pulito e tasta esclusivamente le 5 patch metalliche (4 angoli + centro), evitando collisioni fuori dalle patch.
* **Protezione riscaldatore piatto (`[verify_heater heater_bed]`):** tarata per il piatto originale della M200 (lento sopra gli 85 °C) così raggiunge i `95–105 °C` senza falsi shutdown.
* **Profili OrcaSlicer pronti (`slicer/orcaslicer/`):** profili testati per `PLA`, `ABS`, `PETG`, `PA6`, `PA-CF` e `TPU` con **Raft pieno e liscio stile Z-Suite**, 1° layer spesso per i microfori e `SET_GCODE_OFFSET Z=0.10` nello Start G-code per zero perdite di passi.
