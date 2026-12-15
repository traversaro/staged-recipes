"""Stage browser assets only from the matching upstream wheel.

Experimental binary-repackaging route, not a source build of Flutter.
"""
import shutil
import zipfile
from pathlib import Path, PurePosixPath

root = Path("src/flet_web/web")
assert not root.exists(), "Expected the upstream sdist without generated assets"
prefix = PurePosixPath("flet_web/web")
with zipfile.ZipFile("upstream-web.whl") as wheel:
    for info in wheel.infolist():
        path = PurePosixPath(info.filename)
        if info.is_dir() or not path.is_relative_to(prefix):
            continue
        rel = path.relative_to(prefix)
        assert ".." not in rel.parts
        # These are Node CLI launchers, not browser resources. In particular
        # python.exe is a native Windows PE binary and must not enter noarch.
        if rel.as_posix() in {"pyodide/python.exe", "pyodide/python.bat", "pyodide/python"}:
            continue
        out = root.joinpath(*rel.parts)
        out.parent.mkdir(parents=True, exist_ok=True)
        with wheel.open(info) as src, out.open("wb") as dst:
            shutil.copyfileobj(src, dst)

for name in ("index.html", "flutter_bootstrap.js", "main.dart.js",
             "main.dart.wasm", "canvaskit/canvaskit.wasm",
             "pyodide/pyodide.mjs", "assets/NOTICES"):
    assert (root / name).is_file(), name
