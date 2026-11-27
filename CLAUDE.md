# Claude instructions

Follow [AGENTS.md](AGENTS.md) for project-wide agent rules.

## Releasing

When releasing or bumping a version, follow the **Releasing** section in [CONTRIBUTING.md](CONTRIBUTING.md#releasing).

Every release must update, together:

- `src/mdshelf/__init__.py` (`__version__`)
- `CHANGELOG.md`
- git annotated tag `vX.Y.Z` + push (when the user confirms)
- PyPI (`python -m build` then `twine upload dist/*`)
- docs/README if needed for that release

Do not leave git, PyPI, and docs on different versions.
