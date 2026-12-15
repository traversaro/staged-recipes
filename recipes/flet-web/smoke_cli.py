"""Smoke-test installed conda-forge CLI and local flet-web package together."""
from pathlib import Path
import os
import signal
import socket
import subprocess
import tempfile
import time
import urllib.request

with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / "demo.py"
    script.write_text(
        'import flet as ft\n'
        'def main(page):\n'
        '    page.add(ft.Text("Flet from conda"))\n'
        'ft.run(main)\n', encoding="utf-8")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = dict(os.environ, FLET_WEB_NO_CDN="1", BROWSER="true", PIP_NO_INDEX="1")
    with tempfile.TemporaryFile(mode="w+t") as log:
        proc = subprocess.Popen(
            ["flet", "run", "--web", "--hidden", "--host", "127.0.0.1",
             "--port", str(port), str(script)],
            env=env, stdout=log, stderr=log, start_new_session=True)
        try:
            for _ in range(60):
                if proc.poll() is not None:
                    raise RuntimeError(f"CLI exited: {proc.returncode}")
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as r:
                        assert r.status == 200 and b"flutter_bootstrap.js" in r.read()
                        print("flet run --web: HTTP 200 with Flutter bootstrap")
                        break
                except OSError:
                    time.sleep(.5)
            else:
                raise RuntimeError("CLI server not ready")
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=10)
            log.seek(0)
            print(log.read())

    # Check static packaging separately from actually running browser Python.
    # flet publish writes a browser-side dependency list; micropip may still
    # need access to app wheels (including flet), even when no-cdn is set.
    subprocess.run(
        ["flet", "publish", "--no-cdn", "--python-version", "3.14", str(script)],
        env=env, cwd=tmp, check=True, timeout=60)
    dist = Path(tmp) / "dist"
    for rel in ("app.tar.gz", "index.html", "pyodide/pyodide.mjs",
                "pyodide/python_stdlib.zip", "main.dart.wasm"):
        assert (dist / rel).stat().st_size > 0, rel
    import json
    assert json.loads((dist / "pyodide/package.json").read_text())["version"] == "314.0.7"
    print("flet publish --no-cdn: static output and matching bundled Pyodide OK")
