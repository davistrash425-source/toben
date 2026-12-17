**Status: v1 working locally; not published** (updated 2026-12-17)

## Goal
Package and ship toben v1: a Claude Code mod that shows a card above the prompt box with a **Route** button. Route reads the typed prompt, runs the router locally, and switches the session's model. The model is downloaded onto the user's computer (never sent anywhere). Clean new repo, separate from the private capstone repo (`../capstone-token-optimizer`).

## Done
- `src/toben/`: router (`router.py`, `model.py`), weights download + SHA-256 check (`weights.py`, home `~/.toben`), tier→model config (`config.py`, `~/.toben/toben.toml`), stdio server for the mod (`serve.py`), CLI `toben route | download | where | serve-stdio` (`cli.py`).
- `training/export_weights.py`: converts the capstone MVP model (`build/option-8/models/app`) into safetensors + JSON (no pickle). Output in `dist/weights/` (gitignored), also copied to `~/.toben/models/main/` for local testing.
- `tests/`: 14 pass (`.venv/Scripts/python.exe -m pytest -q`); the 3 slow ones match the MVP router's numbers exactly. `ruff check .` clean.
- `mod/`: the Claude Code mod (plugin.json, hooks/register.tsx, types). `claude plugin validate mod` passes. Root `.claude-plugin/marketplace.json` lists it (source `./mod`).
- `uv build` → 10 KB wheel, no weights. `toben` installed on PATH with `uv tool install` for testing.
- `.github/workflows/ci.yml` (ruff + pytest). `git init` done, nothing committed (David commits).

## Mod v2 (2026-12-17, David's idea)
- v1 (Route button + `/model` via `$.command.run`) routed but never switched the model: the press hook awaited everything and hit the 10 s `ui.press` limit; `$.command.run` also only runs once the session is idle.
- v2: toben is a mode. `/model toben` or `/toben` turns it on (a `command.run` hook answers `/model toben` itself); picking another model, `/toben` again or the card's **Turn off** button turns it off. While on: card above the prompt box; `prompt.submit` routes the prompt (within the hook's time budget, else keeps the current model); `turn.step` sets `model` on every main-loop request of that turn (subagents untouched). The router starts in the background when the mode turns on.
- The mod API has no way to add an entry to the app's model dropdown, so `/model toben` is the closest.

## Mod v3 (2026-12-17): toben in the model picker
- David wants "toben" as an entry in the desktop app's model picker. Claude Code has one custom picker entry: env `ANTHROPIC_CUSTOM_MODEL_OPTION=toben` (+ `_NAME`, `_DESCRIPTION`), read at startup; the id is sent to the API as-is, so the mod's `turn.step` hook rewrites model `toben` -> routed model (fallback `sonnet`). `prompt.submit` routes when `$.session.model()` is `toben`; the card shows only then. The `/toben` command and Turn-off button were removed (mode = the picker).
- DONE 2026-12-17: env vars added to `~/.claude/settings.json` (backup `settings.json.bak-toben`). Needs a Claude Code restart, then test. Desktop caveat from the docs: local Desktop sessions may need the variable in a saved local environment instead; a value in settings.json `env` is ignored if Desktop sets the same variable itself. Unverified: how Desktop draws the entry, and whether the engine accepts the unknown id `toben` before `turn.step` runs.

- INSTALLED 2026-12-17 for all sessions: `claude plugin marketplace add C:/Users/david/Desktop/Projects/toben` + `claude plugin install toben@toben --scope user` (reads `mod/` live from this repo; option command=toben). Edit `mod/` here from now on, not the dev-mods copy. Waiting on David's test after a restart.

- 2026-12-17: env var reaches the session but "toben" did NOT show in the desktop picker (desktop draws its own list). Added `modelPicker.options=[{model:"toben"}]` to `~/.claude/settings.json` (backup `settings.json.bak-toben2`); untested. Fallback: type `/model toben`.

## Mod v6 (2026-12-17): card with Route + Auto buttons (current)
- Route pressed before the router is ready: shows `router starting, press Route again in a moment` (not an error, no toast). Real failures (cannot start, stopped) still show in red.
- Restyled 2026-12-17: rounded border (`promptBorder`), `toben` in `claude` colour, model in tier colour (1 success, 2 suggestion, 3 warning, 4 error), thin line bars `━━━───` (Text, not Boxes; scores: green < 2.5, yellow < 3.5, red); details = aligned grid of fixed-width columns (label 14, bar 13, figure 5): tier 1-4 column, then the 11 scores spread evenly over as many columns as fit `bodyColumns` (column 30 cells + gap 3; fixed after the last 3 scores ran off the card) (desktop text is proportional, so spaces can't align), buttons Route / Auto / Details|Hide on the right. Not yet seen in the app.
- + **Details / Hide details** button (after a route): expands the card with a tier-chance line and the 11 field scores as 5-cell bars, three per row, cut to `maxRows - 3` rows. `Routed` now carries `tier_probs` and `fields` (serve.py already sent them). Test seeds state with an in-test store (state.get/state.set hooks) and needs `ui.redraw()` after the press.
- The card has **Route** (reads the draft with `$.prompt.read`, routes it within 8 s, pins the model for the NEXT prompt sent; `prompt.submit` uses the pinned model once, without re-routing) and **Auto: on/off** (routes every prompt on send). Status line shows the result whether or not Auto is on. David originally asked for a Route button; v5 had wrongly replaced it with a toggle.

## Mod v5 (earlier): card above the message box
- `mod/hooks/register.tsx`: `ui.render` on `AbovePrompt` draws a one-row card: `toben`, a status line (off / on / routing / last pick / error) and a **Turn on / Turn off** button (`toggle($)`). Routing logic unchanged (`prompt.submit` + `turn.step`; also active when the session model is `toben`). `chip.tsx` removed; `hooks/card.test.tsx` passes (`claude plugin test` in the dev-mods copy). `modelPicker` removed from settings (backup `.bak-toben3`); env vars kept.

## Mod v4 (earlier, replaced): the chip
- Neither `ANTHROPIC_CUSTOM_MODEL_OPTION` nor `modelPicker` puts an entry in the DESKTOP picker (the env var does reach the session). David chose a chip instead.
- `mod/hooks/chip.tsx` (a `Client` surface module) drawn by a `ui.render` hook on `BesidePrompt` (the gutter beside the message box). Click -> `surface.post({toggle:true})` -> `ui.message` hook toggles `card.enabled` and warms the router. Chip text: `toben` (off), `toben · on`, `toben …` (starting/routing), `toben · <model>`, `toben !` (error; toast says why). AbovePrompt card removed.
- Routing: `prompt.submit` routes when chip is on OR session model is `toben`; `turn.step` rewrites main-loop requests to the routed model, and any request naming `toben` (fallback `sonnet`).
- `mod/hooks/chip.test.tsx`: 2 pass (`claude plugin test`; run it in the dev-mods copy, which has the engine's types/tsconfig). The test kit doesn't run a Client's module: assert on the Client element's props.
- Settings still in `~/.claude/settings.json`: env ANTHROPIC_CUSTOM_MODEL_OPTION* (useful in the terminal) and `modelPicker` (does nothing on desktop; offer to remove). Backups: `settings.json.bak-toben`, `.bak-toben2`.

## How toben is installed on David's machine (2026-12-17)
- The marketplace install (`toben@toben`) loaded in terminal sessions but NOT in new desktop sessions, so it was uninstalled. Now `~/.claude/settings.json` env has `CLAUDE_CODE_PLUGIN_DIRS=C:\Users\david\Desktop\Projects\toben\mod` (backup `settings.json.bak-toben4`): every session loads the mod straight from the repo as `toben@inline` (verified in a headless session's debug log). Edits to `mod/` apply in new sessions.

- Known limit: in a new desktop session the card only appears after the first message (the app starts Claude Code on first send). Offered to persist Auto across sessions ($.store) so the first message is routed; David said leave it.

## In progress
- 2026-12-17: history published. `history/` holds v1.1-v2.1 (code snapshots from the capstone repo, VERSION.md each, README road, DATA.md, data/labels.jsonl = 2,456 non-private rows, docs/). Commits are one per version with git tags v1.1..v2.1 (pushed). GitHub releases v1.1-v1.7 exist (joblib attached). HF `Davi876598/token-manager-router-model`: folders v1.1/..v1.7/ + model card (commit 2f25a32), tags v1.1-v1.7 (that commit) and v2.1 (42563c7, what toben pins). Package + mod version 2.1.0.
- NEXT: PyPI. `.github/workflows/publish.yml` publishes on a non-v1 GitHub release via trusted publishing (environment `pypi`). Waiting for David to log in at pypi.org; then add a pending publisher: project `toben`, owner `davistrash425-source`, repo `toben`, workflow `publish.yml`, environment `pypi`. Then `gh release create v2.1 --latest` (triggers publish), check https://pypi.org/project/toben/.
- After that: David reviews the private repo, then make it public on his yes (`gh repo edit --visibility public --accept-visibility-change-consequences`). Until public, the GitHub marketplace install line in README won't work for others.
- Never publish: capstone data/raw (David's real messages), share/, the third-party PDFs.

## Decisions / gotchas
- Weights: HF Hub, pinned revision + manifest SHA-256. Safetensors + JSON so the user's machine never unpickles downloaded files. mord/sklearn not needed at runtime (ordinal LR reimplemented in numpy, `tier_probs`).
- `TOBEN_MODEL_DIR` = use a local folder instead of downloading. `TOBEN_HOME`, `TOBEN_CONFIG`, `TOBEN_MODEL_REPO`, `TOBEN_MODEL_REVISION` also exist.
- The mod starts `toben serve-stdio` lazily on the first Route press (model load ~5 s, ~1 GB RAM), then ~55 ms per route. Model switch = `$.command.run({command:'model', args})`, same as typing `/model`.
- Mod validator rule: `$` may only be passed to top-level functions in register.tsx.
- Install torch from the CPU index: `--index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match` (uv).
- Never copy private data from the capstone repo (`data/raw/`, `share/`, session logs).

## Open questions
- HF repo name for the weights, and when to make the GitHub repo (private first?).
- Publish to PyPI (name `toben` was free on 2026-12-17).
