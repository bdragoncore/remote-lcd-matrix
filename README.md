# remote-matrix-display

REST API service to control a 20x2 HD44780-compatible character LCD over Wi-Fi
via a **DFRobot FireBeetle ESP32-E**.

## Architecture

```
Browser/curl  ──HTTP──►  Python REST API  ──HTTP──►  FireBeetle ESP32-E  ──GPIO──►  HD44780 LCD
                              │
                          local JSON
                          state file
```

The Python service runs on a local computer or Raspberry Pi. It never touches
the LCD GPIO directly — all display updates are sent over the local network to
the ESP32 firmware, which owns the physical LCD wiring.

## Prerequisites

- **uv** — Python package manager (see <https://docs.astral.sh/uv/>)
- Python 3.12+
- Arduino IDE or PlatformIO with ESP32 board support
- A DFRobot FireBeetle ESP32-E
- A 20×2 HD44780-compatible character LCD
- 10 kΩ potentiometer (contrast), breadboard, jumper wires

## Setup

```bash
# Clone or create the project directory, then:
uv init --lib --name remote-matrix-display
uv add fastapi uvicorn[standard] pydantic httpx
uv add --dev pytest pytest-asyncio ruff
cp .env.example .env
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `RMD_ESP32_BASE_URL` | `http://firebeetle-lcd.local` | Base URL of the ESP32 |
| `RMD_API_TOKEN` | *(empty)* | Bearer token for mutating endpoints |
| `RMD_STATE_FILE` | `.data/lcd-state.json` | Local state persistence path |
| `RMD_HTTP_TIMEOUT_SECONDS` | `3` | HTTP client timeout |

The service binds to `127.0.0.1` by default. To accept LAN connections, set
`--host 0.0.0.0` — only do this on a trusted network.

## Run

```bash
uv run uvicorn remote_matrix_display.app:create_app --factory --reload
```

With a host override for LAN access:

```bash
uv run uvicorn remote_matrix_display.app:create_app --factory --host 0.0.0.0 --reload
```

## Python REST API

See [`firmware/firebeetle_lcd/API.md`](firmware/firebeetle_lcd/API.md) for the
ESP32 firmware's REST API reference — the Python service proxies these endpoints.

### Health check (public)

```bash
curl http://127.0.0.1:8000/health
```

```json
{"status":"ok","service":"remote-matrix-display"}
```

### Get current display

```bash
curl http://127.0.0.1:8000/api/v1/display
```

### Set display lines (max 20 chars each)

```bash
curl -X PUT http://127.0.0.1:8000/api/v1/display \
  -H "Content-Type: application/json" \
  -d '{"line1":"Hello","line2":"World"}'
```

### Clear display

```bash
curl -X POST http://127.0.0.1:8000/api/v1/display/clear
```

### Restore last persisted state

```bash
curl -X POST http://127.0.0.1:8000/api/v1/display/restore
```

### Stream text (typewriter mode)

Append characters at a cursor that wraps at the end of a row and,
after the second row, clears and restarts at the top-left. Characters
are written straight to the LCD (the persisted line-state model is not
updated by this endpoint).

```bash
curl -X POST http://127.0.0.1:8000/api/v1/display/print \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello world","speed":60,"clear":true}'
```

- `text` — string to write (required).
- `speed` — ms between characters for a typewriter reveal
  (default `0` = write immediately).
- `clear` — clear the display and home the cursor first.

### ESP32 status

```bash
curl http://127.0.0.1:8000/api/v1/esp32/status
```

### Authenticated request

Set `RMD_API_TOKEN` in `.env`, then:

```bash
curl -X PUT http://127.0.0.1:8000/api/v1/display \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-token" \
  -d '{"line1":"Secure","line2":"Message"}'
```

## Firmware

The firmware is in `firmware/firebeetle_lcd/`. It provides a
[REST API](firmware/firebeetle_lcd/API.md) for LCD control.

### PlatformIO (recommended)

```bash
cp firmware/firebeetle_lcd/secrets.h.example firmware/firebeetle_lcd/secrets.h
# edit secrets.h with your Wi-Fi credentials
pio run -d firmware -e firebeetle2 -t upload --upload-port /dev/ttyUSB0
```

### Arduino IDE

1. Open `firmware/firebeetle_lcd/firebeetle_lcd.ino`.
2. Select board: **DFRobot FireBeetle ESP32-E**.
3. Upload.
4. Open Serial Monitor (115200 baud) to find the assigned IP.
5. Update `RMD_ESP32_BASE_URL` in `.env` to match.

## Firmware wiring (HD44780 20×2, 4-bit mode)

| LCD pin | Label | FireBeetle | Silkscreen |
|---------|-------|------------|------------|
| 1 | VSS | GND | GND |
| 2 | VDD | 5 V (VCC) | VCC |
| 3 | VEE | GND (full contrast) | — |
| 4 | RS | GPIO 16 | D11 |
| 5 | R/W | GND (write-only) | — |
| 6 | E | GPIO 17 | D10 |
| 7–10 | D0–D3 | NC | — |
| 11 | D4 | GPIO 21 | SDA |
| 12 | D5 | GPIO 22 | SCL |
| 13 | D6 | GPIO 25 | D2 |
| 14 | D7 | GPIO 26 | D3 |
| 15 | A | 220 Ω → 5 V | VCC |
| 16 | K | GND | GND |

> **Warning:** LCD VDD requires 5 V. Do not power the LCD from the FireBeetle's
> 3.3 V rail. Connect VDD only when USB-C 5 V is present. Verify all wiring
> before powering on.

## Quality

```bash
uv run ruff check .
uv run pytest
```

## Security

- This service is designed for **trusted LAN use only**.
- Do **not** expose the ESP32 or the Python API directly to the public internet.
- Use the optional `RMD_API_TOKEN` for basic protection.
- For remote access, place the API behind a reverse proxy with TLS (e.g.,
  nginx + Let's Encrypt) and a VPN.

## bdragoncore reference

Inspected <https://github.com/bdragoncore>. The
[`solar-beetle`](https://github.com/bdragoncore/solar-beetle) repository shares
the same FireBeetle ESP32-E hardware and demonstrates the OTA / Wi-Fi / HTTP
patterns used here, but no Python starter or template library from that account
was relevant to this project. No package named `bdragoncore` was used or
invented.
