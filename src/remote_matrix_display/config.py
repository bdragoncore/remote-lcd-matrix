from os import environ


class Settings:
    esp32_base_url: str = environ.get("RMD_ESP32_BASE_URL", "http://firebeetle-lcd.local")
    api_token: str = environ.get("RMD_API_TOKEN", "")
    state_file: str = environ.get("RMD_STATE_FILE", ".data/lcd-state.json")
    http_timeout_seconds: float = float(environ.get("RMD_HTTP_TIMEOUT_SECONDS", "3"))
