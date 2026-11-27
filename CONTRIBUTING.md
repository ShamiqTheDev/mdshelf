# Contributing

## Setup

```bash
git clone https://github.com/ShamiqTheDev/mdshelf && cd mdshelf
python -m venv .venv && . .venv/bin/activate
pip install -e .
```

Run against a folder:

```bash
mdshelf . --no-open
```

The UI lives in `src/mdshelf/static/index.html` (no frontend build step). The server and CLI are under `src/mdshelf/`.

## Tests

```bash
python -m unittest discover -s tests -v
```

CI runs the same command on Python 3.9, 3.12 and 3.13 (see `.github/workflows/ci.yml`).

## Issues and pull requests

- Open an issue for bugs or clear feature ideas; include OS, Python version, and steps to reproduce when you can.
- Prefer a focused PR with a short description of why the change helps.
- Keep behaviour honest in docs: only describe features that exist in the code.

## Releasing

Every release must keep **git**, **PyPI**, and **docs** on the same version. Agents (Cursor, Claude, and others) must follow this checklist; do not skip steps.

### Version source

- Package version lives only in `src/mdshelf/__init__.py` as `__version__` (Hatch reads it).
- SemVer: patch for docs/fixes, minor for features, major for breaking CLI/behaviour.

### Checklist

1. Bump `__version__` in `src/mdshelf/__init__.py`.
2. Add a `## X.Y.Z` section to `CHANGELOG.md`.
3. Keep README/docs accurate; README images and file links that must work on PyPI use absolute GitHub URLs on `main`.
4. Commit the version + changelog (+ docs) on `main`.
5. Create an annotated tag: `git tag -a vX.Y.Z -m "vX.Y.Z"`.
6. Push after confirmation: `git push origin main --tags`.
7. Publish to PyPI so the upload matches the tag:
   ```bash
   . .venv/bin/activate
   python -m build
   twine upload dist/*
   ```
8. Verify at https://pypi.org/pypi/mdshelf/json (Shields.io badges may lag).

### Do not

- Tag without bumping `__version__` and the changelog.
- Upload to PyPI without a matching `vX.Y.Z` tag on GitHub.
- Reuse a version already on PyPI.
- Commit `.pypirc` or API tokens (use `~/.pypirc` only).
