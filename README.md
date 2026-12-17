# toben

**Pick the cheapest Claude model that can do the job. Runs on your computer.**

[PyPI](https://pypi.org/project/toben/) · [Model on Hugging Face](https://huggingface.co/Davi876598/token-manager-router-model) · [How it got here](history/README.md)

toben is a small card above the message box in Claude Code. Type a prompt and press **Route**,
or switch on **Auto**, and toben reads the prompt, gives it a tier and runs it on that tier's
model. Simple prompts go to a fast, cheap model; hard ones go to the strongest.

Your prompts never leave your computer: the router is a small local model (~285 MB),
downloaded once.

## Install

toben has two parts: the router (a Python package) and the card (a Claude Code mod).

**1. The router.** Python 3.11 or newer. Install it as a tool so the `toben` command is on
your PATH, where Claude Code can find it:

```
pipx install toben        # or: uv tool install toben   or: pip install toben
toben download            # the model, ~285 MB, once
```

toben needs PyTorch. On a machine without an NVIDIA GPU, the CPU-only build is much smaller:
`pip install torch --index-url https://download.pytorch.org/whl/cpu` before installing toben.

**2. The card.** In Claude Code in a terminal:

```
/plugin install toben --marketplace davistrash425-source/toben
```

In the Claude desktop app: click **+** next to the message box, then **Plugins**, **Add
marketplace**, enter `davistrash425-source/toben`, and add the **toben** plugin.

If `toben` isn't on the PATH Claude Code sees, set the plugin's `command` option to the full
path of the `toben` command (`where toben` on Windows, `which toben` elsewhere).

## Use

1. Type your prompt, but don't send it yet.
2. Press **Route** on the toben card. The card shows the tier and model: `tier 1 → haiku · 96% sure`.
3. Press **Details** to see why: the chance of each tier and the 11 scores (scope, risk,
   reasoning, …) the pick came from.
4. Send the prompt. It runs on that model.

Or press **Auto** to route every prompt you send, with no button press.

The first route of a session starts the router, which takes a few seconds ("router
starting"). After that a route takes about 55 ms. In a new desktop session the card appears
after your first message.

From a terminal:

```
toben route "fix the typo in README.md"
# tier 1 -> haiku (95% confident)
```

## Configure your tiers

Tiers 1 to 4 are slots: fastest, everyday, strong, strongest. Set which model each one uses
in `~/.toben/toben.toml`:

```toml
threshold = 0.40   # optional: higher = cheaper, but more prompts sent to a model that's too weak

[tiers]
1 = "haiku"
2 = "sonnet"
3 = "opus"
4 = "fable"
```

Any value `/model` accepts works.

## Where things are installed

| What | Where |
|---|---|
| The `toben` command and its code | Wherever pip, pipx or uv installs tools (`pip show toben` shows it) |
| The model | `~/.toben/models/<version>/` |
| Your tier settings | `~/.toben/toben.toml` |
| The card | Claude Code's plugin folder, `~/.claude/plugins/` |

`toben where` prints the model and settings paths. To uninstall: remove the plugin in Claude
Code, `pip uninstall toben` (or `pipx uninstall toben`), and delete `~/.toben`.

## How it works

```
prompt -> DeBERTa-v3-small encoder -> 11 scores (scope, risk, difficulty, ...)
       -> ordinal logistic regression -> P(tier 1..4)
       -> lowest tier where P(a higher tier is needed) <= threshold
```

The card sets the model of each request in the turn you send; it doesn't change your
session's model, so the model picker keeps showing your usual one.

On the validation set (486 messages): tier accuracy 0.776, under-routing 11.7 % (model too
weak), over-routing 10.7 % (stronger than needed). English only, trained on coding prompts.

## The road

This is toben 2.1. Every earlier version of the router, from the first draft (v1.1) to the
last one built on NVIDIA's prompt classifier (v1.7), is in [history/](history/README.md) with
its code, scripts, results and a short write-up. [history/DATA.md](history/DATA.md) explains
the dataset, and [history/data/labels.jsonl](history/data/labels.jsonl) has the published
labels. Each version's model is on Hugging Face under its own tag, and each version has a
[GitHub release](https://github.com/davistrash425-source/toben/releases).

## Privacy

- Routing runs locally. toben sends nothing anywhere.
- The only network call is the one-time model download from
  [Hugging Face](https://huggingface.co/Davi876598/token-manager-router-model), pinned to one
  commit and checked against SHA-256 hashes in the code. Nothing downloaded is unpickled: the
  tier step's numbers ship in the package, and the encoder loads with PyTorch's
  `weights_only` loader.

## Development

```
uv venv && uv pip install -e ".[dev]"
pytest                    # fast tests; the slow ones run once the model is downloaded
ruff check .
claude plugin test mod    # the card's tests
```

Layout: `src/toben/` (router + CLI), `mod/` (the Claude Code card), `training/` (model export),
`tests/`, `history/` (every earlier version).

Releasing: bump the version in `pyproject.toml`, `src/toben/__init__.py` and
`mod/.claude-plugin/plugin.json`, then publish a GitHub release `vX.Y`. GitHub Actions
publishes it to PyPI.

## Credits

The training data includes first prompts from the LMArena Arena Human Preference 140k dataset
and from DevGPT (Xiao, Treude, Hata and Matsumoto, MSR 2024), both CC-BY-4.0. See
[history/DATA.md](history/DATA.md).

## License

MIT
