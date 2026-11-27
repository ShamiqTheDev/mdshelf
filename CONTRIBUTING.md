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
