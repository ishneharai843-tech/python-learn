# python-learn

A minimal Python learning/sandbox repository. As of this writing it contains only documentation and no application code, dependency manifests, or tests.

## Cursor Cloud specific instructions

- Language/runtime: Python 3.12 (`python3`, `pip3`). There is no `python` alias; use `python3`.
- The repo currently has no `requirements.txt` / `pyproject.toml`, no tests, and no build step. There is nothing to install or build until code is added.
- Virtual environments work via the standard `python3 -m venv` (the `python3.12-venv` system package is preinstalled in the VM snapshot). Typical dev loop once code exists: `python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`.
- Run scripts directly with `python3 <file>.py`. Run tests with `pytest` (install it into a venv; not preinstalled in the base interpreter).
- When adding dependencies, create a `requirements.txt` (or `pyproject.toml`) so the startup update script can install them automatically.
