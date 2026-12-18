# OrcaSlicer Profiles for Zortrax M200 (Klipper)

These profiles are tuned specifically for the **Zortrax M200** running Klipper on the **stock perforated FR4 build plate** with a 0.4 mm nozzle.

## How to Import
1. Open **OrcaSlicer** (`v2.3+`).
2. Go to **File → Import → Import Configs...**
3. Select the `.json` files inside `machine/`, `process/`, and `filament/`.
4. In the machine preset (`M200 - N0.4 Klipper`), update **Host / IP** (`print_host`) to your own Mainsail/Fluidd address.

## Key Tuning Highlights
- **Solid Z-Suite-Style Raft:** Uses `4` raft layers, a thick `0.35 mm × 0.65 mm` first layer at `15 mm/s` to anchor mechanically into the perforated plate holes, a `6–8 mm` outer expansion lip for easy spatula removal, and `support_interface_spacing: 0` with 2 rectilinear top interface layers for a flat, mirror-smooth base.
- **No Extruder Skipping on First Layer:** The start G-code applies `SET_GCODE_OFFSET Z=0.10` right after `G28` (and resets it to `0` at print end) so the thick first raft layer flows freely into the micro-perforations without choking the nozzle.
- **Fast Bed Warmup for PLA / PETG / TPU:** Uses `40 °C` bed temperature (just enough to soften the first raft layer into the holes without waiting 10+ minutes for the slow stock bed). `ABS` and `PA6/PA-CF` use `105 °C`.
- **Mirror Top Surface:** `top_surface_line_width: 0.48 mm` with `monotonicline` pattern at `30–38 mm/s`.
- **Dimensional Accuracy:** Includes `xy_contour_compensation: 0.12 mm` (`0.15 mm` on PA6) and `pressure_advance: 0.04` for Direct Drive PLA/PA6.

> **Nylon / PA6 Tip:** Always dry PA6 thoroughly (`75–80 °C` for 6–8 hours) before printing to avoid moisture bubbles and opaque/foamy walls, and keep the enclosure closed during printing.
