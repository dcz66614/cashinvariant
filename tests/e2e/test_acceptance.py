"""Integration checks that require AppTest and exercise report export offline."""

from html import unescape
import json
from pathlib import Path
import re
import sys

import pytest
from streamlit.runtime.media_file_manager import MediaFileManager
from streamlit.testing.v1 import AppTest

from cashinvariant.cli import main

from test_ui_smoke import APP, FAIL_FIXTURE, FIXTURE_DIR


def test_upload_and_export(monkeypatch):
    # Keep the real AppTest media manager so the registered report downloads
    # can be fetched after the script run ends.
    managers = []
    original = MediaFileManager.__init__

    def remember_manager(self, *args, **kwargs):
        original(self, *args, **kwargs)
        managers.append(self)

    monkeypatch.setattr(MediaFileManager, "__init__", remember_manager)
    source = (FIXTURE_DIR / f"{FAIL_FIXTURE}.json").read_bytes()
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.file_uploader(key="upload").upload("events.json", source, "application/json").run()
    app.button(key="run").click().run()
    assert not app.exception

    json_button, html_button = [button.proto for button in app.get("download_button")]
    manager = managers[-1]
    report = json.loads(manager.read_file(Path(json_button.url).name).content)
    assert report["status"] == "FAIL"
    assert report["first_violation"]["seq"] == 4
    assert report["first_state_mismatch"]["seq"] == 5

    html_url = manager.execute_deferred(html_button.deferred_file_id)
    html = manager.read_file(Path(html_url).name).content.decode()
    assert "<title>CashInvariant audit report</title>" in html
    assert report["input_sha256"] in html


@pytest.fixture
def block_network():
    # The hook is scoped to this test via the flag. It also sees calls made
    # from Streamlit's AppTest script thread and captures caught exceptions.
    active = True
    attempts = []
    intercepted = {
        "socket.connect", "socket.sendto", "socket.sendmsg", "socket.getaddrinfo",
        "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo",
    }

    def audit(event, args):
        if active and event in intercepted:
            attempts.append(event)
            raise PermissionError(f"T013 offline test blocked {event}")

    sys.addaudithook(audit)
    try:
        yield
    finally:
        active = False
        print(f"Intercepted outbound socket/DNS attempts: {len(attempts)} {attempts}")
        assert not attempts


def test_cli_and_ui_without_network(block_network, tmp_path):
    html = tmp_path / "report.html"
    assert main([
        "audit", str(FIXTURE_DIR / f"{FAIL_FIXTURE}.json"),
        "--report", str(tmp_path / "report.json"), "--html", str(html),
    ]) == 1
    assert not re.search(r"""https?://|wss?://|(?:src|href)=["']//|@import\b""",
                         unescape(html.read_text()), re.IGNORECASE)
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.selectbox(key="fixture").select(FAIL_FIXTURE).run()
    app.button(key="run").click().run()
    assert not app.exception
    assert any(">FAIL</h2>" in element.value for element in app.markdown)
