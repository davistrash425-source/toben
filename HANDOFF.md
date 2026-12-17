**Status: toben 2.1.0 released** (updated 2026-12-17)

## Goal
toben: a Claude Code card that routes each prompt to the cheapest model that can do it, with a
local router. Published on PyPI, Hugging Face and GitHub, with the full history of the router
(v1.1 to v2.1) in `history/`.

## Done
- `src/toben/`: router (`router.py`, `model.py`), model download pinned to one Hugging Face
  commit with SHA-256 checks (`weights.py`), tier config (`config.py`, `~/.toben/toben.toml`),
  stdio server for the card (`serve.py`), CLI `toben route | download | where | serve-stdio`.
  `tier_lr.json` (the ordinal LR's 14 numbers) ships in the package.
- `mod/`: the card (`hooks/register.tsx`): **Route** (routes the draft, pins the model for the
  next prompt), **Auto** (routes every prompt on send), **Details** (tier chances + 11 scores in
  an aligned grid). `turn.step` sets the model on each main-loop request of the turn.
- `history/`: v1.1 to v2.1 snapshots from the capstone repo, a `VERSION.md` each, the road
  (`history/README.md`), `DATA.md`, `data/labels.jsonl` (2,456 non-private rows), `docs/`.
- Releases: git tags + GitHub releases v1.1 to v2.1 (v2.1 = Latest); Hugging Face
  `Davi876598/token-manager-router-model` has folders and tags for every version; PyPI
  `toben` 2.1.0 via trusted publishing (`.github/workflows/publish.yml`, environment `pypi`).
- `site/`: toben.dev, a static site (Vercel project `toben`, root `site/`). `python site/build.py`
  writes `site/public/` (gitignored; Vercel runs the build). Look from the claude.ai design
  artifact "Token Manager waitlist page" (Site B); copy follows the README, not the design's
  pre-launch waitlist text (no waitlist, login or Codex/OpenCode: none of those exist).
- Tests: 15 pytest (slow ones compare with the MVP), 3 mod tests, ruff clean, CI green.

## In progress
- Nothing. toben.dev is live; `site/` was merged into `main` (PR #2), and Vercel builds
  production from `main`, so site edits go live on push.

## Decisions / gotchas
- Release: bump version in `pyproject.toml`, `src/toben/__init__.py`,
  `mod/.claude-plugin/plugin.json`, then `gh release create vX.Y`. Releases named `v1.*` are
  history and never publish.
- New model: push it to Hugging Face, then update `REVISION` and `SHA256` in `weights.py`, and
  copy the new `tier_lr.json` (from `training/export_weights.py`) into `src/toben/`.
- The desktop app's model picker can't be extended; the card is the interface there.
- Fixed 2026-12-17: the card was missing in a new session until the first message, because
  `$.session.model()` can fail before the first turn and that skipped the whole `AbovePrompt`
  hook. `isTobenModel` now treats a failure as "not toben"; a mod test covers it. The mod alone
  went to 2.1.1 (`mod/.claude-plugin/plugin.json`) so installs are offered the fix; the Python
  package stays 2.1.0.
- Mod validator rule: `$` may only be passed to top-level functions in `register.tsx`.
- Install torch from the CPU index when developing on a machine without CUDA.
- Never publish the capstone repo's private data: `data/raw/` (David's real messages),
  `share/`, the third-party PDFs.

## Open questions
- None.
