# Support for SSD1322 256x64 4bpp grayscale OLED displays (Zortrax M200 / NHD-3.12-25664)
#
# Based on Klipper's uc1701.py display framework (GNU GPLv3).
import logging
from .. import bus
from . import font8x14, uc1701

BACKGROUND_PRIORITY_CLOCK = 0x7fffffff00000000
TextGlyphs = {'right_arrow': b'\x1a', 'degrees': b'\xf8'}

# Precompute 2-pixel (2-bit -> 1-byte 4bpp) lookup table for fast text rendering
_NIBBLE_LUT = (0x00, 0x0F, 0xF0, 0xFF)


def _draw_rect(buf, w, x0, y0, x1, y1, val=0xFF):
    for y in range(max(0, y0), min(48, y1 + 1)):
        row = buf[y]
        for x in range(max(0, x0), min(w, x1 + 1)):
            row[x] = val


def _draw_outline_rect(buf, w, x0, y0, x1, y1, t=2):
    _draw_rect(buf, w, x0, y0, x1, y0 + t - 1)
    _draw_rect(buf, w, x0, y1 - t + 1, x1, y1)
    _draw_rect(buf, w, x0, y0, x0 + t - 1, y1)
    _draw_rect(buf, w, x1 - t + 1, y0, x1, y1)


def _draw_circle_outline(buf, cx, cy, r_outer, r_inner):
    r_out2 = r_outer * r_outer
    r_in2 = r_inner * r_inner
    for y in range(48):
        dy = y - cy
        for x in range(48):
            dx = x - cx
            d2 = dx * dx + dy * dy
            if r_in2 <= d2 <= r_out2:
                buf[y][x] = 0xFF


def _build_zortrax_icons():
    icons = {}

    # 1) Big "i" Info icon (matching Zortrax M200 Info screen)
    b_info = [bytearray(48) for _ in range(48)]
    _draw_circle_outline(b_info, 24, 9, 6.5, 4.0)
    # Outlined "i" body with serifs
    _draw_outline_rect(b_info, 48, 15, 19, 28, 23, t=2)   # top serif
    _draw_outline_rect(b_info, 48, 19, 22, 28, 42, t=2)   # vertical stem
    _draw_outline_rect(b_info, 48, 14, 41, 33, 45, t=2)   # bottom serif
    # Clear inside of stem/serifs for clean outlined Zortrax look
    _draw_rect(b_info, 48, 21, 21, 26, 43, val=0x00)
    icons['z_info'] = b_info

    # 2) Big Nozzle / Extruder icon (Home screen)
    b_home = [bytearray(48) for _ in range(48)]
    _draw_outline_rect(b_home, 48, 14, 4, 33, 12, t=2)    # heatsink top
    _draw_outline_rect(b_home, 48, 18, 12, 29, 20, t=2)   # throat
    _draw_outline_rect(b_home, 48, 10, 20, 37, 32, t=2)   # heater block
    # Nozzle cone
    for i in range(10):
        y = 32 + i
        x_l = 18 + (i * 5) // 10
        x_r = 29 - (i * 5) // 10
        b_home[y][x_l] = 0xFF
        b_home[y][x_l + 1] = 0xFF
        b_home[y][x_r] = 0xFF
        b_home[y][x_r - 1] = 0xFF
    _draw_rect(b_home, 48, 22, 41, 25, 43)                # nozzle tip
    _draw_rect(b_home, 48, 8, 45, 39, 46)                 # build plate line
    icons['z_home'] = b_home

    # 3) Big 3D Cube icon (Printing screen)
    b_print = [bytearray(48) for _ in range(48)]
    _draw_outline_rect(b_print, 48, 8, 14, 32, 38, t=2)   # front face
    for i in range(10):                                   # isometric top & side
        b_print[14 - i][8 + i] = 0xFF
        b_print[14 - i][9 + i] = 0xFF
        b_print[14 - i][32 + i] = 0xFF
        b_print[14 - i][33 + i] = 0xFF
        b_print[38 - i][32 + i] = 0xFF
        b_print[38 - i][33 + i] = 0xFF
    _draw_rect(b_print, 48, 18, 4, 42, 5)
    _draw_rect(b_print, 48, 41, 4, 42, 29)
    icons['z_print'] = b_print

    # Convert 48x48 1-byte-per-pixel to 48 rows x 24 bytes (4bpp packed)
    packed = {}
    for name, grid in icons.items():
        rows = []
        for r in range(48):
            row_bytes = bytearray(24)
            for c in range(24):
                hi = 0xF0 if grid[r][c * 2] else 0x00
                lo = 0x0F if grid[r][c * 2 + 1] else 0x00
                row_bytes[c] = hi | lo
            rows.append(bytes(row_bytes))
        packed[name] = rows
    return packed


_BIG_ICONS = _build_zortrax_icons()


class SSD1322:
    def __init__(self, config):
        self.spi = bus.MCU_SPI_from_config(config, 0, default_speed=1000000)
        dc_pin = config.get("dc_pin")
        self.mcu_dc = bus.MCU_bus_digital_out(
            self.spi.get_mcu(), dc_pin, self.spi.get_command_queue()
        )
        self.reset = uc1701.ResetHelper(
            config.get("reset_pin", None), self.spi
        )
        pwr_pin = config.get("pwr_pin", None)
        self.mcu_pwr = None
        if pwr_pin is not None:
            self.mcu_pwr = bus.MCU_bus_digital_out(
                self.spi.get_mcu(), pwr_pin, self.spi.get_command_queue()
            )
        self.contrast = config.getint("contrast", 0x9F, minval=0, maxval=255)
        self.invert = config.getboolean("invert", False)
        self.flip = config.getboolean("flip", False)

        # 256x64 4bpp => 64 rows x 128 bytes/row (2 pixels per byte)
        # Active SSD1322 column window for 256px wide glass: 0x1C .. 0x5B (64 cols * 4px)
        self.col_offset = 0x1C
        self.rows = 64
        self.row_bytes = 128
        self.vram = [bytearray(self.row_bytes) for _ in range(self.rows)]
        self.old_vram = [bytearray(b'\xAA' * self.row_bytes) for _ in range(self.rows)]

        # Pre-expand 8x16 VGA font to 4-byte-per-row 4bpp lookup
        self.font = [self._expand_char(c) for c in font8x14.VGA_FONT]
        self.icons = {}

    def _expand_char(self, glyph):
        rows = []
        for b in glyph:
            r = bytearray(4)
            r[0] = _NIBBLE_LUT[(b >> 6) & 3]
            r[1] = _NIBBLE_LUT[(b >> 4) & 3]
            r[2] = _NIBBLE_LUT[(b >> 2) & 3]
            r[3] = _NIBBLE_LUT[b & 3]
            rows.append(bytes(r))
        return rows

    def _send_raw(self, data, is_data=False):
        self.mcu_dc.update_digital_out(
            is_data, reqclock=BACKGROUND_PRIORITY_CLOCK
        )
        for i in range(0, len(data), 32):
            self.spi.spi_send(
                data[i:i + 32], reqclock=BACKGROUND_PRIORITY_CLOCK
            )

    def _cmd(self, c, params=None):
        self._send_raw([c], is_data=False)
        if params:
            self._send_raw(params, is_data=True)

    def init(self):
        if self.mcu_pwr is not None:
            mcu = self.mcu_pwr.get_mcu()
            curtime = mcu.get_printer().get_reactor().monotonic()
            print_time = mcu.estimated_print_time(curtime)
            minclock = mcu.print_time_to_clock(print_time + 0.050)
            self.mcu_pwr.update_digital_out(1, minclock=minclock)
        self.reset.init()

        remap = [0x06, 0x11] if self.flip else [0x14, 0x11]
        self._cmd(0xFD, [0x12])          # Unlock OLED driver IC
        self._cmd(0xAE)                  # Display OFF
        self._cmd(0xB3, [0x91])          # Display Clock Divide / Oscillator Freq
        self._cmd(0xCA, [0x3F])          # Multiplex Ratio: 64MUX
        self._cmd(0xA2, [0x00])          # Display Offset: 0
        self._cmd(0xA1, [0x00])          # Display Start Line: 0
        self._cmd(0xA0, remap)           # Re-map & Dual COM Line Mode
        self._cmd(0xB5, [0x00])          # GPIO disabled
        self._cmd(0xAB, [0x01])          # Enable internal VDD regulator
        self._cmd(0xB4, [0xA0, 0xFD])    # Display Enhancement A
        self._cmd(0xC1, [self.contrast]) # Contrast Current
        self._cmd(0xC7, [0x0F])          # Master Contrast Current (max)
        self._cmd(0xB9)                  # Linear Gray Scale Table
        self._cmd(0xB1, [0xE2])          # Phase Length
        self._cmd(0xD1, [0x82, 0x20])    # Display Enhancement B
        self._cmd(0xBB, [0x1F])          # Pre-charge Voltage
        self._cmd(0xB6, [0x08])          # Second Pre-charge Period
        self._cmd(0xBE, [0x07])          # VCOMH Voltage
        self._cmd(0xA7 if self.invert else 0xA6)  # Normal / Inverted display
        self._cmd(0xA9)                  # Exit Partial Display
        self._cmd(0xAF)                  # Display ON
        self.flush()

    def flush(self):
        for row_idx in range(self.rows):
            new_row = self.vram[row_idx]
            old_row = self.old_vram[row_idx]
            if new_row == old_row:
                continue
            c_start = 0
            while c_start < 64:
                off = c_start * 2
                if new_row[off] != old_row[off] or new_row[off + 1] != old_row[off + 1]:
                    break
                c_start += 1
            if c_start >= 64:
                continue
            c_end = 63
            while c_end > c_start:
                off = c_end * 2
                if new_row[off] != old_row[off] or new_row[off + 1] != old_row[off + 1]:
                    break
                c_end -= 1
            self._cmd(0x15, [self.col_offset + c_start, self.col_offset + c_end])
            self._cmd(0x75, [row_idx, row_idx])
            self._cmd(0x5C)
            self._send_raw(new_row[c_start * 2:(c_end + 1) * 2], is_data=True)
            old_row[:] = new_row

    def set_glyphs(self, glyphs):
        for glyph_name, glyph_data in glyphs.items():
            icon = glyph_data.get("icon16x16")
            if icon is not None:
                left = self._expand_char(icon[0])
                right = self._expand_char(icon[1])
                self.icons[glyph_name] = [left[r] + right[r] for r in range(16)]

    def write_text(self, x, y, data):
        if y < 0 or y >= 4:
            return
        if x + len(data) > 32:
            data = data[:32 - min(x, 32)]
        byte_x = x * 4
        base_row = y * 16
        for ch in bytearray(data):
            glyph_rows = self.font[ch]
            for r in range(16):
                self.vram[base_row + r][byte_x:byte_x + 4] = glyph_rows[r]
            byte_x += 4

    def write_graphics(self, x, y, data):
        if x < 0 or x >= 32 or y < 0 or y >= 4 or len(data) != 16:
            return
        glyph_rows = self._expand_char(data)
        byte_x = x * 4
        base_row = y * 16
        for r in range(16):
            row = self.vram[base_row + r]
            g = glyph_rows[r]
            for i in range(4):
                row[byte_x + i] ^= g[i]

    def write_glyph(self, x, y, glyph_name):
        big = _BIG_ICONS.get(glyph_name)
        if big is not None:
            # Draw 48x48 big icon on the right side (x_px = 204 -> byte 102, y_px = 8..55)
            byte_x = 102
            for r in range(48):
                self.vram[8 + r][byte_x:byte_x + 24] = big[r]
            return 0
        icon = self.icons.get(glyph_name)
        if icon is not None and x < 31 and 0 <= y < 4:
            byte_x = x * 4
            base_row = y * 16
            for r in range(16):
                self.vram[base_row + r][byte_x:byte_x + 8] = icon[r]
            return 2
        ch = TextGlyphs.get(glyph_name)
        if ch is not None:
            self.write_text(x, y, ch)
            return 1
        return 0

    def clear(self):
        zeros = bytearray(self.row_bytes)
        for row in self.vram:
            row[:] = zeros

    def get_dimensions(self):
        return (25, 4)
