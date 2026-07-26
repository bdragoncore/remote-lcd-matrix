from __future__ import annotations

from datetime import UTC, datetime

import httpx

from remote_matrix_display.esp32_client import Esp32Client
from remote_matrix_display.models import LCD_COLS, LcdLineRequest
from remote_matrix_display.storage import LcdStateStore

BLANK = " " * LCD_COLS


class DisplayService:
    def __init__(self, esp32: Esp32Client, store: LcdStateStore) -> None:
        self._esp32 = esp32
        self._store = store

    async def get_display(self) -> dict:
        state = self._store.load()
        state["line1"] = state["line1"].rstrip()
        state["line2"] = state["line2"].rstrip()
        return state

    async def set_display(self, req: LcdLineRequest) -> dict:
        padded_line1 = req.line1.ljust(LCD_COLS)
        padded_line2 = req.line2.ljust(LCD_COLS)
        try:
            await self._esp32.send_lcd(padded_line1, padded_line2)
        except httpx.HTTPError as exc:
            msg = f"ESP32 unreachable: {exc}"
            raise httpx.HTTPStatusError(
                msg, request=exc.request, response=getattr(exc, "response", None)
            ) from exc
        return self._store.save(req.line1, req.line2)

    async def clear_display(self) -> dict:
        try:
            await self._esp32.send_lcd(BLANK, BLANK)
        except httpx.HTTPError as exc:
            msg = f"ESP32 unreachable: {exc}"
            raise httpx.HTTPStatusError(
                msg, request=exc.request, response=getattr(exc, "response", None)
            ) from exc
        return self._store.save("", "")

    async def restore_display(self) -> dict:
        state = self._store.load()
        padded_line1 = state["line1"].ljust(LCD_COLS)
        padded_line2 = state["line2"].ljust(LCD_COLS)
        try:
            await self._esp32.send_lcd(padded_line1, padded_line2)
        except httpx.HTTPError as exc:
            msg = f"ESP32 unreachable: {exc}"
            raise httpx.HTTPStatusError(
                msg, request=exc.request, response=getattr(exc, "response", None)
            ) from exc
        state["updated_at"] = datetime.now(UTC).isoformat()
        return state

    async def get_esp32_status(self) -> dict:
        try:
            return await self._esp32.fetch_status()
        except httpx.HTTPError as exc:
            msg = f"ESP32 unreachable: {exc}"
            raise httpx.HTTPStatusError(
                msg, request=exc.request, response=getattr(exc, "response", None)
            ) from exc

    async def print_text(self, text: str, speed: int = 0, clear: bool = False) -> dict:
        try:
            return await self._esp32.print_text(text, speed, clear)
        except httpx.HTTPError as exc:
            msg = f"ESP32 unreachable: {exc}"
            raise httpx.HTTPStatusError(
                msg, request=exc.request, response=getattr(exc, "response", None)
            ) from exc
