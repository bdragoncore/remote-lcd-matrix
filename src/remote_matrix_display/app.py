from __future__ import annotations

from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from remote_matrix_display.config import Settings
from remote_matrix_display.esp32_client import Esp32Client, FakeEsp32Client
from remote_matrix_display.models import (
    ErrorResponse,
    HealthResponse,
    LcdLineRequest,
    LcdLineResponse,
    LcdPrintRequest,
)
from remote_matrix_display.service import DisplayService
from remote_matrix_display.storage import LcdStateStore


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = Settings()

    store = LcdStateStore(settings.state_file)
    if settings.esp32_base_url:
        esp32: Esp32Client | FakeEsp32Client = Esp32Client(
            settings.esp32_base_url, settings.http_timeout_seconds
        )
    else:
        esp32 = FakeEsp32Client()

    service = DisplayService(esp32, store)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.service = service
        app.state.settings = settings
        yield
        await esp32.close()

    app = FastAPI(title="remote-matrix-display", lifespan=lifespan)
    app.state.service = service
    app.state.settings = settings

    token_checker = _make_token_checker(settings)

    @app.exception_handler(httpx.HTTPStatusError)
    async def httpx_error_handler(
        request: Request, exc: httpx.HTTPStatusError  # noqa: ARG001
    ) -> JSONResponse:
        msg = f"ESP32 communication failed: {exc}"
        return JSONResponse(
            status_code=502,
            content=ErrorResponse(detail=msg).model_dump(),
        )

    @app.get("/health", response_model=HealthResponse)
    async def health():
        return HealthResponse(status="ok", service="remote-matrix-display")

    @app.get("/api/v1/display", response_model=LcdLineResponse)
    async def get_display(request: Request):
        svc: DisplayService = request.app.state.service
        state = await svc.get_display()
        return LcdLineResponse(
            line1=state["line1"],
            line2=state["line2"],
            updated_at=state["updated_at"],
            esp32_configured=bool(settings.esp32_base_url),
        )

    @app.put("/api/v1/display", response_model=LcdLineResponse)
    async def set_display(req: LcdLineRequest, request: Request):
        token_checker(request)
        svc: DisplayService = request.app.state.service
        state = await svc.set_display(req)
        return LcdLineResponse(
            line1=state["line1"],
            line2=state["line2"],
            updated_at=state["updated_at"],
            esp32_configured=bool(settings.esp32_base_url),
        )

    @app.post("/api/v1/display/clear", response_model=LcdLineResponse)
    async def clear_display(request: Request):
        token_checker(request)
        svc: DisplayService = request.app.state.service
        state = await svc.clear_display()
        return LcdLineResponse(
            line1=state["line1"],
            line2=state["line2"],
            updated_at=state["updated_at"],
            esp32_configured=bool(settings.esp32_base_url),
        )

    @app.post("/api/v1/display/restore", response_model=LcdLineResponse)
    async def restore_display(request: Request):
        token_checker(request)
        svc: DisplayService = request.app.state.service
        state = await svc.restore_display()
        return LcdLineResponse(
            line1=state["line1"].rstrip(),
            line2=state["line2"].rstrip(),
            updated_at=state["updated_at"],
            esp32_configured=bool(settings.esp32_base_url),
        )

    @app.post("/api/v1/display/print")
    async def print_display(req: LcdPrintRequest, request: Request):
        token_checker(request)
        svc: DisplayService = request.app.state.service
        return await svc.print_text(req.text, req.speed, req.clear)

    @app.get("/api/v1/esp32/status")
    async def esp32_status(request: Request):
        svc: DisplayService = request.app.state.service
        return await svc.get_esp32_status()

    return app


def _make_token_checker(settings: Settings):
    token = settings.api_token

    def checker(request: Request) -> None:
        if not token:
            return
        auth = request.headers.get("Authorization", "")
        if auth != f"Bearer {token}":
            raise HTTPException(status_code=403, detail="Invalid or missing API token")

    return checker
