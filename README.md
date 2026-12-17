# toben

**Pick the cheapest Claude model that can do the job. Runs on your computer.**

toben is a small card above the message box in Claude Code. Turn it on, and every prompt you send is read, given a tier, and run on that tier's model. Simple prompts go to a fast, cheap model; hard ones go to the strongest.

Your prompts never leave your computer: the router is a small local model (~285 MB), downloaded once on first use.

## Install

Two parts: the router (Python) and the Claude Code mod.

```
pip install toben
toben download
```

Then in Claude Code:

```
/plugin install toben --marketplace davistrash425-source/toben
```

Requires Python 3.11+. In the terminal you can also add toben to `/model`: set `ANTHROPIC_CUSTOM_MODEL_OPTION=toben` in the `env` block of `~/.claude/settings.json` and restart. The desktop app's model picker can't be extended, so use the card there.

## Use

1. Type your prompt, but don't send it yet.
2. Press **Route** on the toben card above the message box. The card shows the tier and model (`tier 1 → haiku`).
3. Press **Details** to expand the card: the chance of each tier and the 11 scores (scope, risk, difficulty, …) the pick came from.
4. Send the prompt: it runs on that model.

Or press **Auto: off** to turn on **Auto**, and every prompt you send is routed for you.

From a terminal:

```
toben route "fix the typo in README.md"
# tier 1 -> haiku (95% confident)
```

## Configure your tiers

Tiers 1 to 4 are slots: fastest, everyday, strong, strongest. Set which model each one uses in `~/.toben/toben.toml`:

```toml
threshold = 0.40   # optional: higher = cheaper, but more prompts sent to a model that's too weak

[tiers]
1 = "haiku"
2 = "sonnet"
3 = "opus"
4 = "fable"
```

Any value `/model` accepts works. `toben where` shows where the model and the config live.

## How it works

```
prompt -> DeBERTa-v3-small encoder -> 11 scores (scope, risk, difficulty, ...)
       -> ordinal logistic regression -> P(tier 1..4)
       -> lowest tier where P(a higher tier is needed) <= threshold
```

On the validation set: tier accuracy 0.776, under-routing 11.7 %, over-routing 10.7 %. English only, trained on coding prompts.

## The road

toben is version 2.1. Every earlier version of the router, from the first draft (v1.1) to
the last one built on NVIDIA's classifier (v1.7), is in [history/](history/README.md) with its
code, scripts, results and a short write-up, and [history/DATA.md](history/DATA.md) explains
the dataset. Each version's model is on Hugging Face under its own tag.

## Privacy

- Routing runs locally. toben sends nothing anywhere.
- The only network call is the one-time model download (~285 MB) from [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model), pinned to one commit and checked against SHA-256 hashes in the code. The tier step's numbers ship in the package, so nothing downloaded is unpickled; the encoder loads with PyTorch's `weights_only` loader.

## Development

```
uv venv && uv pip install -e ".[dev]"
pytest              # fast tests; slow ones run once the model is downloaded
```

Layout: `src/toben/` (router + CLI), `mod/` (Claude Code mod), `training/` (export scripts), `tests/`, `history/` (every earlier version).

## Credits

The training data includes first prompts from the LMArena Arena Human Preference 140k
dataset and from DevGPT (Xiao, Treude, Hata and Matsumoto, MSR 2024), both CC-BY-4.0. See
[history/DATA.md](history/DATA.md).

## License

MIT
