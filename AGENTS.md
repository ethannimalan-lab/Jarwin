# Jarwin development

- Work directly in this repository on Windows 11 with 64-bit Python 3.12. Keep development local. Do not push, publish, upload, enable sync or create releases. Local commits are fine.
- Keep webcam data in memory only. Never record, transmit, log or commit frames or landmarks. Use pretrained models and synthetic landmarks for tests. Keep network access in setup only.
- Use `setup.bat` for dependencies and model verification. Keep the runtime in `.venv`. Avoid system-wide changes.
- Keep recognition independent of camera and Win32 calls. Use monotonic timestamps, pixel geometry and hand-relative thresholds. Keep capture bounded to the newest frame.
- Start disabled. Preserve the global emergency disable, foreground checks, release requirement and dry-run mode. Avoid manipulating the user's windows during automated checks.
- Run `.\.venv\Scripts\python.exe -m unittest discover -v` with Jarwin closed. Use `.\run.bat --dry-run --frames 120` for an authorized local camera smoke test. Report actual measurements and distinguish simulated tests from physical gestures.
- Update README.md when changing shortcuts, setup, settings or gesture behavior. Keep deferred work in ROADMAP.md.
