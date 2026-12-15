"""Stage browser assets from a source-built frontend or matching upstream wheel.

Experimental binary-repackaging route, not a source build of Flutter.
"""
import shutil
import zipfile
from pathlib import Path, PurePosixPath

root = Path("src/flet_web/web")
assert not root.exists(), "Expected the upstream sdist without generated assets"
# The hybrid CI experiment stages the Flutter client compiled from the exact
# upstream tag as a separate local source. Only Pyodide is taken from the wheel
# in that mode; never silently use the wheel's Flutter output instead.
compiled = Path("compiled-web")
if compiled.is_dir():
    assert (compiled / "main.dart.wasm").is_file()
    assert (compiled / "main.dart.js").is_file()
    shutil.copytree(compiled, root)
    print("Staged source-built Flutter client; adding only Pyodide from wheel")

prefix = PurePosixPath("flet_web/web")
with zipfile.ZipFile("upstream-web.whl") as wheel:
    for info in wheel.infolist():
        path = PurePosixPath(info.filename)
        if info.is_dir() or not path.is_relative_to(prefix):
            continue
        rel = path.relative_to(prefix)
        assert ".." not in rel.parts
        if compiled.is_dir() and rel.parts[0] != "pyodide":
            continue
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
