# AGENTS.md

Read `HANDOFF.md` first and keep it updated after each meaningful step.

- Python package: `src/toben/`. Tests: `.venv/Scripts/python.exe -m pytest -q`. Lint: `.venv/Scripts/ruff.exe check .`
- Claude Code mod: `mod/` (validate with `claude plugin validate mod`).
- Model weights are never committed: they live on the Hugging Face Hub and in `~/.toben` on the user's computer.
- The owner commits; don't commit or push unless asked.
