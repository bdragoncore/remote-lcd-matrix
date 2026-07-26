# REST API — FireBeetle ESP32-E LCD

Base URL: `http://matrix-lcd.local` (mDNS) or `http://<esp32-ip>`

## Endpoints

### GET /health

Health check. No auth.

Response:
```json
{"status":"ok"}
```

### GET /api/v1/status

ESP32 status and current display state.

Response:
```json
{"status":"ok", "uptime": 42, "line1": "Hello", "line2": "World"}
```

### PUT /api/v1/lcd

Set both lines at once. Each line is padded/truncated to 20 characters.

Request:
```json
{"line1": "Hello", "line2": "World"}
```

Response:
```json
{"status":"ok", "line1": "Hello               ", "line2": "World               "}
```

### POST /api/v1/lcd/line

Set a single line (0 or 1). Stops scrolling on that line.

Request:
```json
{"line": 0, "text": "Hello"}
```

Response:
```json
{"status":"ok", "line": 0, "text": "Hello               "}
```

### POST /api/v1/lcd/clear

Clear the entire display and stop all scrolling.

Response:
```json
{"status":"ok"}
```

### POST /api/v1/lcd/scroll

Start scrolling text on a line. The full string rotates through the
20-column window with a seamless wrap-around marquee effect. Stops
scrolling on that line first before starting.

Request:
```json
{"line": 0, "text": "Long message to scroll...", "speed": 300}
```

`speed` — interval between scroll steps in milliseconds (default 300,
minimum 50).

Response:
```json
{"status":"ok", "line": 0, "speed": 300}
```

### POST /api/v1/lcd/scroll/stop

Stop scrolling on a line and freeze the current window.

Request:
```json
{"line": 0}
```

Response:
```json
{"status":"ok", "line": 0}
```

---

## Response format

All endpoints return JSON. Success uses HTTP 200:

```json
{"status":"ok"}
```

Client errors use the matching HTTP status (400, 404):

```json
{"error":"description"}
```

## Status codes

| Code | Meaning |
|------|---------|
| 200  | Success |
| 400  | Bad request (missing/invalid body) |
| 404  | Not found |
| 405  | Method not allowed |
| 500  | Internal error |
