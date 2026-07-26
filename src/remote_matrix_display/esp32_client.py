from __future__ import annotations

import httpx


class Esp32Client:
    def __init__(self, base_url: str, timeout: float = 3.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(base_url=self._base_url, timeout=httpx.Timeout(timeout))

    async def close(self) -> None:
        await self._client.aclose()

    async def send_lcd(self, padded_line1: str, padded_line2: str) -> dict:
        payload = {"line1": padded_line1, "line2": padded_line2}
        resp = await self._client.put("/api/v1/lcd", json=payload)
        resp.raise_for_status()
        return resp.json()

    async def fetch_status(self) -> dict:
        resp = await self._client.get("/api/v1/status")
        resp.raise_for_status()
        return resp.json()

    async def print_text(self, text: str, speed: int = 0, clear: bool = False) -> dict:
        payload = {"text": text, "speed": speed, "clear": 1 if clear else 0}
        resp = await self._client.post("/api/v1/lcd/print", json=payload)
        resp.raise_for_status()
        return resp.json()


class FakeEsp32Client:
    def __init__(self, base_url: str = "", timeout: float = 3.0) -> None:
        self.base_url = base_url
        self._timeout = timeout
        self.last_payload: dict | None = None
        self.status: dict = {"status": "ok", "uptime": 0}

    async def close(self) -> None:
        pass

    async def send_lcd(self, padded_line1: str, padded_line2: str) -> dict:
        self.last_payload = {"line1": padded_line1, "line2": padded_line2}
        return {"status": "ok", **self.last_payload}

    async def fetch_status(self) -> dict:
        return dict(self.status)

    async def print_text(self, text: str, _speed: int = 0, _clear: bool = False) -> dict:
        return {"status": "ok", "queued": len(text)}
