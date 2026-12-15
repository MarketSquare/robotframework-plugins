# Installing PlatynUI (preview)

Commands are in uv form. For a new environment, Poetry and venv + pip forms, and the general troubleshooting (wrong interpreter, PEP 668, old Python), see `rf-setup` (plugin `rf-core`): `uv add <pkg>` is `poetry add <pkg>` (pip alternative: `.venv/bin/python -m pip install <pkg>`), and `uv run <cmd>` is `poetry run <cmd>` or `.venv/bin/<cmd>`. Versions and floors checked on PyPI 2026-09-26.

Package `robotframework-PlatynUI`. The documented `PlatynUI.BareMetal` library exists only as **dev builds** (Python ≥ 3.12). An install without a version resolves the old 0.9.2, which is a different library.

```bash
uv add "robotframework-PlatynUI>=0.14.0.dev26,<0.15"          # library   # pip: pip install "robotframework-PlatynUI>=0.14.0.dev26,<0.15"
uv add "robotframework-PlatynUI[cli]>=0.14.0.dev26,<0.15"     # library + platynui-cli
```

- The `.dev26` lower bound lets the installer take dev builds for PlatynUI only: no `--prerelease allow` or `--pre`. Don't pin one build (`==0.14.0.devN`): PlatynUI deletes old dev builds from PyPI. `<0.15` keeps 0.15 out.
- In a project with a `uv.lock`, a locked build that PlatynUI deleted makes `uv sync --locked` fail: run `uv lock --upgrade-package robotframework-PlatynUI`.
- The wheel is prebuilt: it bundles the compiled `platynui-native` runtime. No Rust toolchain or git checkout is needed.
- Linux also needs a running AT-SPI2 accessibility bus and, recommended, an X11 session: see `platform-setup.md`.
- The optional CLI and inspector come with the extras `[cli]` and `[inspector]`, at the library's version (see `cli-and-inspector.md`). Outside a project only: `uv tool install "platynui-cli>=0.14.0.dev26,<0.15"`.
