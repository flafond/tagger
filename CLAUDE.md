# Project Commands & Conventions

## Environment & Dependencies
- Use `uv` for all Python operations; never use bare `pip`, `python`, or manual virtualenvs.
- Add package: `uv add <package>` (or `uv add --dev <package>`)
- Sync environment: `uv sync`

## Testing & Quality
- Run all tests: `uv run pytest`
- Run a single test file: `uv run pytest tests/test_file.py`
- Format code: `uv run ruff format .`
- Lint & autofix: `uv run ruff check --fix .`
- Typecheck: `uv run mypy src`
- Code duplication: `uv run jscpd --format python --threshold 4 ./src`

## Code Layout & Rules
- Use the `src/` layout for application code and mirror its structure in `tests/`.
- Add type annotations to all public functions.
- Keep code relatively DRY, refactoring when code duplication exceeds 5%
