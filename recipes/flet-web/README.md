
# Flet Web 1.1.4 — conda-forge investigation (2026-12-15)

## Status

This branch is an experimental, reproducible local-channel proof of concept, NOT an upstream staged-recipes submission. The source-build/third-party-license approval gates are not resolved. No upstream PR or channel upload has been made.

The recipe builds the Python ASGI server from its sdist, adds only the matching version's web assets from the upstream wheel, removes Pyodide's native Windows Node launcher and companion CLI scripts, and produces a noarch: python package. No pip dependency resolution during the recipe build.

## Existing packages

Checked conda-forge main-channel Anaconda API data on 2026-12-15 and corresponding feedstock recipes:

| Package | Version | Notes |
|---|---|---|
| flet | 1.1.4 | noarch, Python >=3.11, imports, CLI entry point |
| flet-cli | 1.1.4 | noarch, exact flet + flet-platform-assets pins |
| flet-platform-assets | 1.1.4 | noarch, Pillow and resvg-py |
| repath | 0.9.0 | available |
| resvg-py | 0.5.0 | available |
| dart-sdk | 3.14.3 | existing platform-specific upstream SDK repackage; not Flutter SDK |
| flet-web | absent | this recipe |
| flutter / flutter-sdk | Flutter toolchain not established | required for source build |

Feedstock links: https://github.com/conda-forge/flet-feedstock,
https://github.com/conda-forge/flet-cli-feedstock,
https://github.com/conda-forge/flet-platform-assets-feedstock,
https://github.com/conda-forge/dart-sdk-feedstock.

The existing flet Python package requires oauthlib >=3.2.2, httpx >=0.28.1, repath >=0.9.0, msgpack-python >=1.1.0, typing_extensions. No extra compiled runtime needed beyond those dependencies for the host Python package itself. CLI dependencies already packaged: watchdog >=4.0.0, packaging >=25.0, qrcode >=7.4.2, cookiecutter >=2.6.0, binaryornot <0.5, chardet <6, rich >=13.0.0; flet-platform-assets requires pillow >=11.3.0 and resvg-py >=0.5,<0.6. Keep exact lockstep pins across Flet packages, not a loose minor/major range: upstream explicitly tries to reinstall a mismatched optional package.

## flet-web dependency mapping

| PyPI Requires-Dist | Conda |
|---|---|
| flet==1.1.4 | flet ==1.1.4 |
| fastapi>=0.115.12 | fastapi >=0.115.12 |
| websockets>=13.0 | websockets >=13.0 |
| uvicorn>=0.35.0 | uvicorn >=0.35.0 |
| uvicorn[standard]>=0.35.0 (platform-dependent marker) | uvicorn-standard >=0.35.0 |
| httptools>=0.9.0 (Windows ARM, Python >=3.12) | upstream marker needs explicit Windows ARM solver/runtime check |

Conda uvicorn-standard 0.56.0 has __unix and __win variants, on Unix including uvloop and on Windows colorama. No host-platform selector needed in the experimental noarch recipe for the standard extra. Windows ARM is currently blocked in main-channel metadata: no win-arm64 artifacts were found for websockets (mandatory), watchfiles (uvicorn-standard), watchdog and resvg-py (CLI stack). httptools, msgpack-python, pyyaml and pillow do have win-arm64 artifacts. A noarch package alone does not guarantee these native dependencies are available. Python minimum follows conda-forge 3.11, not upstream PyPI 3.10. Existing flet already requires >=3.11.

## Artifacts

Both artifacts downloaded and SHA256 verified from https://pypi.org/pypi/flet-web/1.1.4/json:

* flet_web-1.1.4.tar.gz: 32,547 bytes; 84c7d436ef1619046762cea26bd319281e0ba3155f288ba82464857546225dda.
* flet_web-1.1.4-py3-none-any.whl: 30,053,741 bytes; 028eaea32478505aadcad313007631814bab28506f81d76206f3dc69f99827e8.

The sdist explicitly lacks the web directory; upstream strips it after building the wheel. Wheel includes main.dart.js (~11.5 MiB unpacked), main.dart.wasm (~9.3 MiB), CanvasKit, Skwasm, fonts, MediaKit JS assets, Flutter assets/NOTICES, Pyodide runtime 314.0.7 with CPython 3.14.2 (wasm32 / Emscripten 5.0.3), precompiled stdlib zip, micropip 0.11.1 and packaging 26.1 browser wheels. Pyodide's python.exe is genuinely PE (MZ magic); never mistake the upstream any-wheel tag for proof all files are arch-neutral. Browser WASM target is architecture-independent with respect to conda host. The prepare_assets.py script stages only flet_web/web, avoids installing wheel Python code, excludes the native launcher and CLI wrappers.

Upstream `FLET_WEB_PATH` overrides the bundled root, useful for a separately provisioned frontend, but an asset-less flet-web conda package would not provide the complete web extra by default. Its normal package path is relative to flet_web.__file__, so no activation scripts or fixed prefix needed.

## Three different use cases

1. Dynamic web application: Python runs on host and Flutter in browser, exchanging MessagePack over WebSocket. `flet run --web` / `ft.run(main, view=ft.AppView.WEB_BROWSER)` or an ASGI app. No Flutter SDK or Pyodide required at runtime for this mode. With no-CDN mode local CanvasKit and bundled fonts are served; complete offline international font coverage still needs browser testing.
2. `flet publish`: static/browser Python via Pyodide; local runtime, lockfile, JS worker, micropip/packaging are relevant. Python packages for browser are a different ABI/ecosystem and cannot be replaced with normal host conda packages. Test a standalone published app separately, including dependencies and CDN-free behavior. Some user application dependencies may still require browser wheel downloads.
3. `flet build web`: custom Flutter application compile; Flutter SDK, pub cache, app build template, packages/embedding machinery. Not enabled merely by installing flet-web. Do not claim support for arbitrary extensions/custom build offline until tested.

## Source-build route

Source of truth: https://github.com/flet-dev/flet/blob/v1.1.4/.github/workflows/ci.yml (# build_web), https://github.com/flet-dev/flet/blob/v1.1.4/.fvmrc (Flutter 3.47.9), https://github.com/flet-dev/flet/blob/v1.1.4/client/pubspec.lock.

The committed pub-source-manifest.json is an inventory directly derived from the tagged lockfile: 254 hosted pub.dev archives with expected SHA256, 23 path dependencies in Flet monorepo, 8 SDK entries, 2 git dependencies pinned to exact commits:
* flutter_code_editor 0.3.5: flet-dev/flutter-code-editor@789ce786a7fd64ffd5d180d5dceb78166e2178d8.
* flutter_colorpicker 1.1.0: flet-dev/flutter_colorpicker@2696164b1c96048754d6c26741f8d897525a09c1.

Five sample hosted archives (android_file_picker, archive, args, async and audioplayers) independently downloaded and SHA256 matched the normalized manifest. All 254 expected digests are validated as 64-character hex strings. Lockfile requires Dart >=3.13.0,<4 and Flutter >=3.47.0, but use upstream's exact SDK 3.47.9 for consistency. The tested Flutter SDK bundles Dart 3.13.7, so the existing conda Dart 3.14.3 is not an exact SDK match. An independently packaged Dart SDK does not contain Flutter framework, engine web SDK, CanvasKit, Skwasm or flutter tool snapshots. A source-build strategy should therefore:
* establish a separate Flutter SDK build input with pinned Dart / engine revisions, framework, tool snapshots and web engine assets. First prototype may bootstrap official SDK under explicit exception like existing dart-sdk feedstock; full engine source build is a much larger independent project.
* stage full Flet tag archive (not PyPI sdist) and pub dependency archives as hashed sources. 254 hosted archives can use a generated source list. Git repos pin revisions and use prepopulated pub cache or explicit local overrides preserving revisions. Include the 23 monorepo path deps. Check source and license for each archive.
* create isolated PUB_CACHE, populate hosted package dirs plus hosted-hashes from verified archives, stage git package cache and SDK offline; run flutter pub get --offline --enforce-lockfile, then flutter build web --wasm --no-pub; test actual SDK behavior and avoid silent network access. If local git overrides change lockfile, document/review exact diff instead of claiming enforced original lock.
* patch Python and Flutter versions exactly as upstream scripts/common.sh in tagged release workflow (raw tag pyproject versions are 0.1.0; client pubspec version is not authoritative).
* invoke flet_cli.utils.web_fonts.defer_web_fonts on build/web; copy to src/flet_web/web; copy flutter.js.map from SDK web cache for Safari workaround.
* Pyodide is another independent compiled runtime. Pin Pyodide 314.0.7, core archive, CDN precompiled python_stdlib.zip, micropip and packaging (from pyodide-lock.json). Upstream ensure_pyodide downloads these on demand; instead stage hashed inputs up front. Include complete licenses. Full source route requires Pyodide/Emscripten toolchain and browser stdlib/wheel build or separate explicit approval for upstream assets. Could split browser assets into flet-web-client and flet-pyodide-runtime if useful to avoid forcing Pyodide into a dynamic-only backend.
* install flet-web from prepared sdist/tag, invoke pip --no-deps --no-build-isolation; no build downloading from pip, pub or SDK tools.
* Compare generated web files, bundle sizes, manifests and functionality against upstream wheel; do not require byte-identical compiled output until timestamps/toolchain nondeterminism characterized. Test Chromium, Firefox and Safari; WebSocket/control updates, app assets, wasm MIME, static deployment, local fallback fonts.

## Conda-forge policy and licensing

https://conda-forge.org/docs/orga/guidelines/#compiled-objects requires explicit approval for compiled binary repackaging exceptions. The prototype is intentionally marked experimental. Do not submit as a pure Python sdist-only build. Flet, Flutter and third-party Dart/assets licenses are not identical. The recipe stages root Flet Apache-2.0, Pyodide MPL-2.0 and CPython PSF license files plus complete Flutter generated assets/NOTICES; the declared SPDX expression is **provisional**. Audit Flutter engine/Skia, JS libraries, fonts (including font-specific copyright), Pyodide transitive libraries, stdlib and nested wheels. Review their source correspondence and redistribution license obligations; collect licenses of nested wheels individually. Flutter client code and browser-target assets are not normal host-linked DSOs, but it does not waive source policy.

Upstream core helpers `ensure_flet_*_package_installed` call pip/uv on import/version mismatch. Exact flet == version pin makes normal web startup use conda's installed package. Recommend separate flet-feedstock patch to fail with an actionable conda/pixi instruction for missing optional packages instead of modifying the active conda prefix; do not alter Flet's ordinary publishing/build subprocesses indiscriminately. Desktop is separate and upstream 1.1.4 now ships a small Python package downloading native clients; out of scope.

## Local validation (actual, not hypothetical)

rattler-build 0.81.0 on Linux x86_64:
```sh
rattler-build build -r recipes/flet-web/recipe.yaml -m recipes/flet-web/local-variants.yaml -c conda-forge --output-dir output
```
Exit code 0; artifact `flet-web-1.1.4-pyhf69ad22_0.conda`, 25,145,516 bytes (23.98 MiB); SHA256 c2dbe6f252049fa70189336d13a0f6711bcc6115bc8ad6ee4858dc9a25747f39 for first build (before expanded smoke test). Import/pip-check test Python 3.11.18 and 3.15.3, both passed. HTTP 200 for index, flutter bootstrap, JS, WASM, CanvasKit, Pyodide entrypoint, correct WASM magic/content type; WebSocket upgrade. A separate conda-only env Python 3.13 with flet-cli/flet-platform-assets/core existing packages and local flet-web passed pip check and flet --version (Flet 1.1.4 / Flutter 3.47.9), enhanced smoke test with actual MessagePack session registration and control patch containing test text, and `flet run --web --hidden` served HTTP 200. No desktop package. Earlier isolated pip environment also passed both basic and enhanced tests after source rebuild.

Local browser rendering was blocked by missing Chromium and proxy download restrictions, but GitHub Actions run 49491774714 passed actual Chromium rendering, registration, no external requests, and no page errors. Browser screenshot and conda artifact were uploaded. Also locally ran flet publish --no-cdn --python-version 3.14 in the conda environment, generating a static site, app.tar.gz, bundled Pyodide 314.0.7. Static browser-side execution still needs a separate test with the application's browser wheels. No conda build of Flutter itself from source and no Windows/macOS native runtime testing yet.

GitHub Actions experiment workflow builds package and publishes job artifact, then checks integration with existing conda CLI. No production channel publication. Runs 49491396330 and 49491774714 passed; the latter package artifact is https://github.com/traversaro/staged-recipes/actions/runs/49491774714/artifacts/16855029445 and browser screenshot artifact is https://github.com/traversaro/staged-recipes/actions/runs/49491774714/artifacts/16856167733. The separate Flet source frontend experiment [run 49491707635](https://github.com/traversaro/staged-recipes/actions/runs/49491707635) PASSED: Flutter 3.47.9, bundled Dart 3.13.7, pub get --enforce-lockfile (online then offline), flutter build web --wasm --no-pub; no lockfile changes. Compilation took 135.6 s, unpacked browser frontend 63 MB, compressed workflow artifact 21,153,195 bytes, https://github.com/traversaro/staged-recipes/actions/runs/49491707635/artifacts/16855389292. This proves Flet Dart frontend source compilation, not building the whole Flutter SDK/engine from source or hermetic CI. The separate hybrid workflow [run 49492447534](https://github.com/traversaro/staged-recipes/actions/runs/49492447534) takes this specific compiled output, stages it in the recipe and reuses only Pyodide from the pinned wheel. PASSED: built `flet-web-1.1.4-pyhf69ad22_1.conda` (23.99 MiB) from source-built Flutter assets + Python sdist + pinned prebuilt Pyodide; pip check, registration/control update, flet run --web, static publish output, Chromium rendering with external networking blocked (no external requests, no browser errors). [Hybrid package artifact](https://github.com/traversaro/staged-recipes/actions/runs/49492447534/artifacts/16856423165), [hybrid screenshot](https://github.com/traversaro/staged-recipes/actions/runs/49492447534/artifacts/16855854089). This is the preferred working prototype because no Flet-compiled frontend is extracted from upstream's wheel; outstanding work is hermetic build input staging, Flutter SDK and Pyodide binary exception or source-build policy, full license audit. Artifact is a CI intermediate, not a durable conda-forge source URL.

## Recommended sequence

1. Share the reproducible prototype and license/source inventory with flet-feedstock maintainers. Seek approval for reusing browser assets or an explicit Flutter/Pyodide SDK bootstrap exception.
2. Test the exact package on Windows x64, ARM64, macOS x64/ARM and Linux aarch64, including the uvicorn-standard solve and browser actual render.
3. Finish inventory and license expressions; choose package split vs one flet-web package. Test offline dynamic and Pyodide static separately.
4. If no exemption, focus on Flutter SDK/web engine packaging and pub dependency staging. Pyodide can be addressed separately; a source-built Flutter client without Pyodide can still serve dynamic apps but should not falsely advertise full publish support.
5. Submit a new staged-recipes recipe only when these policy/test gates are resolved. Keep existing Flet feedstocks, exact pins and version update coordination.
