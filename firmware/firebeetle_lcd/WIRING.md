# LCD wiring — FireBeetle 2 ESP32-E ↔ HD44780 20×2

**Tested display:** Kyocera DMC20261NY-LY-CME-CPN-1593E20-B0  
**Controller:** HD44780-compatible (ST7066), 5 V logic  
**Mode:** 4-bit, read disabled (R/W tied to GND)

## Pin table

| LCD pin | Label | FireBeetle connection | Silkscreen label |
|---------|-------|-----------------------|------------------|
| 1 | VSS | GND | GND |
| 2 | VDD | **5 V** (USB-C VCC pin) | VCC |
| 3 | VEE | **GND** (no pot — full contrast) | — |
| 4 | RS | GPIO 16 | D11 |
| 5 | R/W | **GND** (tie directly — no read mode) | — |
| 6 | E | GPIO 17 | D10 |
| 7 | D0 | NC | — |
| 8 | D1 | NC | — |
| 9 | D2 | NC | — |
| 10 | D3 | NC | — |
| 11 | D4 | GPIO 21 | SDA |
| 12 | D5 | GPIO 22 | SCL |
| 13 | D6 | GPIO 25 | D2 |
| 14 | D7 | GPIO 26 | D3 |
| 15 | A (anode) | 220 Ω resistor → 5 V | VCC |
| 16 | K (cathode) | GND | GND |

## Notes

- **Do not power VDD from 3.3 V** — the HD44780 requires 5 V.
- VDD is available on the FireBeetle's **VCC pin** (row 2, pin ~16) when USB-C is connected.
- Contrast: VEE is tied to GND for maximum contrast. If the display is too dark, add a resistor divider (e.g. 1 kΩ from 5 V to VEE, 10 kΩ from VEE to GND).
- Backlight: a 220 Ω resistor limits current to ~20 mA. Adjust (100–470 Ω) for desired brightness. Never connect A/K without a resistor.
- Pins D0–D3 (7–10) are left unconnected in 4-bit mode.
