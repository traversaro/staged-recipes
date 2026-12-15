from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

import flet as ft
from fastapi.testclient import TestClient
from flet_web import get_package_web_dir
from flet_web.fastapi import app
from flet.utils.pip import ensure_flet_web_package_installed

assert version("flet-web") == version("flet")
web = Path(get_package_web_dir())
assert not (web / "pyodide/python.exe").exists()
with patch("flet.utils.pip.install_flet_package", side_effect=AssertionError("unexpected installer")):
    ensure_flet_web_package_installed()

def main(page):
    page.add(ft.Text("conda-forge Flet smoke test"))

with TestClient(app(main, no_cdn=True)) as client:
    for url in ("/", "/flutter_bootstrap.js", "/main.dart.js",
                "/main.dart.wasm", "/canvaskit/canvaskit.wasm", "/pyodide/pyodide.mjs"):
        response = client.get(url)
        assert response.status_code == 200, (url, response.status_code)
        assert response.content, url
        if url.endswith(".wasm"):
            assert response.content[:4] == b"\x00asm", url
            assert response.headers["content-type"].split(";")[0] == "application/wasm"
    with client.websocket_connect("/ws"):
        pass
print("Flet Web: matching SDK, local assets and WebSocket upgrade OK")
