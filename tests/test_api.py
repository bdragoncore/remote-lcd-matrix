from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from remote_matrix_display.app import create_app
from remote_matrix_display.config import Settings


@pytest.fixture
def app(tmp_path):
    settings = Settings()
    settings.esp32_base_url = ""
    settings.state_file = str(tmp_path / "lcd-state.json")
    return create_app(settings)


@pytest.fixture
def auth_app(tmp_path):
    settings = Settings()
    settings.esp32_base_url = ""
    settings.api_token = "s3cret"
    settings.state_file = str(tmp_path / "lcd-auth-state.json")
    return create_app(settings)


class TestHealth:
    async def test_health_ok(self, app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["service"] == "remote-matrix-display"


class TestDisplay:
    async def test_get_empty_display(self, app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/display")
        assert resp.status_code == 200
        data = resp.json()
        assert "line1" in data
        assert "esp32_configured" in data

    async def test_put_display(self, app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.put("/api/v1/display", json={"line1": "A", "line2": "B"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["line1"] == "A"
        assert data["line2"] == "B"

    async def test_clear_display(self, app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.put("/api/v1/display", json={"line1": "Hi", "line2": "There"})
            resp = await client.post("/api/v1/display/clear")
        assert resp.status_code == 200
        data = resp.json()
        assert data["line1"] == ""

    async def test_restore(self, app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.put("/api/v1/display", json={"line1": "Saved", "line2": "State"})
            resp = await client.post("/api/v1/display/restore")
        assert resp.status_code == 200
        assert resp.json()["line1"] == "Saved"

    async def test_print_immediate(self, app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/display/print",
                json={"text": "Hi", "clear": True},
            )
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    async def test_print_requires_text(self, app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/v1/display/print", json={"speed": 50})
        assert resp.status_code == 422


class TestAuth:
    async def test_mutate_without_token(self, auth_app):
        transport = ASGITransport(app=auth_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.put("/api/v1/display", json={"line1": "x", "line2": "y"})
        assert resp.status_code == 403

    async def test_mutate_with_valid_token(self, auth_app):
        transport = ASGITransport(app=auth_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.put(
                "/api/v1/display",
                json={"line1": "x", "line2": "y"},
                headers={"Authorization": "Bearer s3cret"},
            )
        assert resp.status_code == 200

    async def test_mutate_with_wrong_token(self, auth_app):
        transport = ASGITransport(app=auth_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.put(
                "/api/v1/display",
                json={"line1": "x", "line2": "y"},
                headers={"Authorization": "Bearer wrong"},
            )
        assert resp.status_code == 403

    async def test_health_public(self, auth_app):
        transport = ASGITransport(app=auth_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/health")
        assert resp.status_code == 200
