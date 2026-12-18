#!/usr/bin/env bash
# Installs the native SSD1322 256x64 OLED display driver into Klipper.
set -euo pipefail

KLIPPER_DIR="${1:-$HOME/klipper}"
DISPLAY_DIR="$KLIPPER_DIR/klippy/extras/display"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -f "$DISPLAY_DIR/display.py" ]; then
    echo "ERROR: Klipper display directory not found at $DISPLAY_DIR"
    echo "Usage: $0 [/path/to/klipper]"
    exit 1
fi

cp "$SCRIPT_DIR/ssd1322.py" "$DISPLAY_DIR/ssd1322.py"
echo "Copied ssd1322.py -> $DISPLAY_DIR/ssd1322.py"

python3 - "$DISPLAY_DIR/display.py" << 'PY'
import sys

p = sys.argv[1]
s = open(p, "r", encoding="utf-8").read()
if "ssd1322" in s:
    print("display.py already registers ssd1322.")
    sys.exit(0)

s = s.replace(
    "from . import aip31068_spi, hd44780, hd44780_spi, st7920, uc1701, menu",
    "from . import aip31068_spi, hd44780, hd44780_spi, st7920, uc1701, ssd1322, menu",
)
s = s.replace(
    "'aip31068_spi':aip31068_spi.aip31068_spi",
    "'aip31068_spi':aip31068_spi.aip31068_spi, 'ssd1322': ssd1322.SSD1322",
)
open(p, "w", encoding="utf-8").write(s)
print("Registered 'ssd1322' in display.py.")
PY

echo "Done! Restart your Klipper service (e.g. sudo systemctl restart klipper)."
