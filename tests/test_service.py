import pytest

from remote_matrix_display.esp32_client import FakeEsp32Client
from remote_matrix_display.models import LcdLineRequest
from remote_matrix_display.service import DisplayService
from remote_matrix_display.storage import LcdStateStore


@pytest.fixture
def service(tmp_path):
    store = LcdStateStore(str(tmp_path / "state.json"))
    esp32 = FakeEsp32Client()
    return DisplayService(esp32, store)


class TestDisplayService:
    async def test_set_and_get(self, service):
        req = LcdLineRequest(line1="Hello", line2="World")
        result = await service.set_display(req)
        assert result["line1"] == "Hello"
        assert result["line2"] == "World"

        state = await service.get_display()
        assert state["line1"] == "Hello"

    async def test_clear(self, service):
        req = LcdLineRequest(line1="Hello", line2="World")
        await service.set_display(req)
        await service.clear_display()
        state = await service.get_display()
        assert state["line1"] == ""
        assert state["line2"] == ""

    async def test_restore(self, service):
        req = LcdLineRequest(line1="Hello", line2="World")
        await service.set_display(req)
        state = await service.restore_display()
        assert state["line1"] == "Hello"
