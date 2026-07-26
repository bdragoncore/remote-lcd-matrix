from remote_matrix_display.esp32_client import FakeEsp32Client


class TestEsp32Client:
    async def test_fake_client_accepts_args(self):
        client = FakeEsp32Client(base_url="http://fake.local", timeout=1.0)
        assert client.base_url == "http://fake.local"
        await client.close()

    async def test_fake_send_lcd_stores_payload(self):
        client = FakeEsp32Client()
        result = await client.send_lcd("Hello               ", "World               ")
        assert result["line1"] == "Hello               "
        assert client.last_payload["line1"] == "Hello               "

    async def test_fake_fetch_status(self):
        client = FakeEsp32Client()
        result = await client.fetch_status()
        assert result["status"] == "ok"
