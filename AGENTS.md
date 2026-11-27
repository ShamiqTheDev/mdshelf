# Agent instructions

This file is for any coding agent working on mdshelf (Cursor, Claude, Codex, Copilot, etc.).

## Docs honesty

Only describe features that exist in the code. Do not invent roadmap items, metrics, or behaviour.

## Releasing (required)

When the user asks to release, tag, publish, or bump the version, follow **[CONTRIBUTING.md — Releasing](CONTRIBUTING.md#releasing)** in full.

You must keep these in sync on every release:

1. `__version__` in `src/mdshelf/__init__.py`
2. `CHANGELOG.md`
3. Git annotated tag `vX.Y.Z` on the release commit
4. Push of `main` and tags (after the user confirms)
5. PyPI upload matching that version
6. Docs/README still accurate (PyPI-visible images use absolute GitHub URLs on `main`)

Do not treat a git tag alone, a docs-only bump, or a PyPI upload alone as a complete release.
