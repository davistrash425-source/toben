"""Build toben.dev into site/public/. Standard library only.

    python site/build.py

Pages share one header and footer, written here once. The look comes from the
"Token Manager waitlist page" design (Site B); the copy follows the README.
"""

import html
import shutil
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "public"
REPO = "https://github.com/davistrash425-source/toben"
PYPI = "https://pypi.org/project/toben/"
HF = "https://huggingface.co/Davi876598/token-manager-router-model"

LOGO = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#1F3BD6" '
    'stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M4 20V14"/>'
    '<path d="M10 20V10"/><path d="M16 20V6"/><path d="M22 20V2"/></svg>'
)
GITHUB_ICON = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.9a3.4 3.4 0 0 0-.9-2.6c3.1-.3 6.4-1.5 6.4-7a5.4 '
    '5.4 0 0 0-1.5-3.8 5 5 0 0 0-.1-3.8s-1.2-.3-3.9 1.5a13.4 13.4 0 0 0-7 0C6.3 1.6 5.1 2 5.1 '
    '2a5 5 0 0 0-.1 3.8A5.4 5.4 0 0 0 3.5 9.6c0 5.4 3.3 6.6 6.4 7a3.4 3.4 0 0 0-.9 2.6V23"/></svg>'
)

NAV = [("docs", "Docs", "/docs"), ("log", "Build log", "/log"),
       ("about", "About", "/about"), ("start", "Get started", "/get-started")]


CURRENT = ' aria-current="page"'
ON = ' class="on"'


def header(active: str) -> str:
    links = "".join(
        f'<a href="{href}"{CURRENT if key == active else ""}>{label}</a>'
        for key, label, href in NAV
    )
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap">
  <a class="brand" href="/" aria-label="toben, home">{LOGO} toben</a>
  <nav class="main-nav" aria-label="Main">{links}</nav>
  <div class="header-actions">
    <a class="btn btn-ghost" href="{REPO}">{GITHUB_ICON} GitHub</a>
    <a class="btn btn-dark" href="/get-started">Install</a>
  </div>
</div></header>"""


FOOTER = f"""<footer class="site-footer">
  <div class="wrap footer-top">
    <div class="footer-about">
      <strong>toben</strong>
      <span>Picks the cheapest Claude model that can do the job. Runs on your computer.</span>
    </div>
    <div class="footer-cols">
      <div class="footer-col"><h2>Product</h2>
        <a href="/docs">Docs</a><a href="/get-started">Get started</a><a href="{PYPI}">PyPI</a></div>
      <div class="footer-col"><h2>Project</h2>
        <a href="/log">Build log</a><a href="/about">About</a><a href="{REPO}">GitHub</a><a href="{HF}">Hugging Face</a></div>
    </div>
  </div>
  <div class="wrap footer-bottom">
    <span>© 2026 toben · MIT License</span>
    <span>No cookies, no tracking on this site.</span>
  </div>
</footer>"""

FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600'
    '&family=JetBrains+Mono&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">'
)

SCRIPT = """<script>
document.querySelectorAll('pre.terminal[data-copy]').forEach(function (pre) {
  var b = document.createElement('button');
  var w = document.createElement('div');
  w.className = 'term-wrap';
  pre.parentNode.insertBefore(w, pre); w.appendChild(pre);
  b.className = 'copy'; b.type = 'button'; b.textContent = 'Copy';
  b.addEventListener('click', function () {
    navigator.clipboard.writeText(pre.getAttribute('data-copy')).then(function () {
      b.textContent = 'Copied'; setTimeout(function () { b.textContent = 'Copy'; }, 1500);
    });
  });
  w.appendChild(b);
});
document.querySelectorAll('[role="tablist"]').forEach(function (list) {
  var tabs = list.querySelectorAll('[role="tab"]');
  tabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute('aria-selected', on ? 'true' : 'false');
        document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
      });
    });
  });
});
</script>"""


def page(active: str, title: str, desc: str, body: str) -> str:
    full = "toben · " + title if title else "toben · the right model for every prompt"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{full}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#F7F6F2">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
{FONTS}
<link rel="stylesheet" href="/style.css">
</head>
<body>
{header(active)}
<main id="main">
{body}
</main>
{FOOTER}
{SCRIPT}
</body>
</html>
"""


def term(lines: str, copy: str | None = None) -> str:
    attr = f' data-copy="{html.escape(copy)}"' if copy else ""
    return f'<pre class="terminal"{attr}>{lines}</pre>'


INSTALL_ROUTER = "pipx install toben\ntoben download"


SETUP_PROMPT = """Set up toben for me: the local router that picks the cheapest Claude model for each prompt (https://toben.dev, source: https://github.com/davistrash425-source/toben). Do each step, check it worked, and tell me what you did.

1. Check that Python 3.11 or newer is installed. If it isn't, stop and tell me how to install it for my system.
2. Install the router as a tool, so the `toben` command is on my PATH: use pipx if I have it, else `uv tool install toben`, else `pip install toben`. If this computer has no NVIDIA GPU, make sure toben's environment gets the CPU-only PyTorch build (index https://download.pytorch.org/whl/cpu), which is much smaller.
3. Run `toben download` to fetch the model (about 285 MB, once).
4. Test it: `toben route "fix the typo in README.md"` should answer with tier 1.
5. Add the card to Claude Code: `claude plugin marketplace add davistrash425-source/toben`, then `claude plugin install toben@toben`.
6. Find the full path of the `toben` command (`which toben`, or `where toben` on Windows). If Claude Code might not see it on its PATH, save it as the plugin's command option: `echo '{"command": "<full path>"}' | claude plugin configure toben@toben --values-stdin`.
7. Tell me to restart Claude Code, then type a prompt and press Route on the toben card (or switch on Auto). Optional: tier models live in ~/.toben/toben.toml."""


def setup_prompt_section(heading_tag: str = "h2") -> str:
    return f"""<section class="wrap ask" id="ask-claude" aria-labelledby="ask-h">
  <div class="ask-copy">
    <span class="kicker">The fastest way</span>
    <{heading_tag} id="ask-h">Let Claude set it up</{heading_tag}>
    <p>Paste this prompt into Claude Code. It installs the router, downloads the model, tests it and adds the card, checking each step as it goes.</p>
    <p class="small">Claude asks before running each command, so you see everything it does.</p>
  </div>
  <div class="ask-prompt">{term(html.escape(SETUP_PROMPT), SETUP_PROMPT)}</div>
</section>"""
INSTALL_CARD = "/plugin install toben --marketplace davistrash425-source/toben"
BAND_ROUTER = term(
    "pipx install toben\ntoben download   <span class='c'># the model, ~285 MB, once</span>",
    INSTALL_ROUTER,
)
DOCS_ROUTER = term(
    "pipx install toben        <span class='c'># or: uv tool install toben   or: pip install toben</span>\n"
    "toben download            <span class='c'># the model, ~285 MB, once</span>",
    INSTALL_ROUTER,
)

# ---------------------------------------------------------------- Home
PICKS = [
    ("rename this variable in utils.py", "fastest", 1),
    ("write tests for the webhook handler", "everyday", 2),
    ("plan our move from REST to GraphQL", "strong", 3),
    ("design a lock-free queue and prove it correct", "strongest", 4),
]
picks = "".join(
    f'<li><span class="msg">“{m}”</span><span class="res"><small>{n}</small>'
    f'<span class="pill-tier">Tier {t}</span></span></li>'
    for m, n, t in PICKS
)
HOME = f"""
<section class="wrap hero">
  <span class="kicker">A model router for Claude Code</span>
  <h1 class="h-display">The right model for every prompt.</h1>
  <p>Most requests don't need the biggest model. toben picks the cheapest one that can do the job, on your own computer, before you spend a single token.</p>
  <div class="hero-actions">
    <a class="btn btn-dark" href="/get-started">Get started</a>
    <a class="btn btn-ghost" href="/docs">Read the docs</a>
  </div>
</section>

<section class="picks" aria-labelledby="picks-h">
  <h2 id="picks-h">What it would pick</h2>
  <ul>{picks}</ul>
  <p>You choose which model sits in each tier. <span>Examples for illustration, not live router output.</span></p>
</section>

<section class="band" id="install">
  <div class="wrap">
    <div class="band-copy">
      <h2>Install it in two minutes.</h2>
      <p>toben 2.1 is out. Install the router, download the model once, then add the card to Claude Code.</p>
    </div>
    <div class="band-steps">
      <span class="label">1 · The router (Python 3.11+)</span>
      {BAND_ROUTER}
      <span class="label">2 · The card, in Claude Code</span>
      {term(INSTALL_CARD, INSTALL_CARD)}
      <span class="note">Rather not type it yourself? <a href="/get-started#ask-claude">Give Claude the setup prompt →</a></span>
    </div>
  </div>
</section>

<section class="wrap faq">
  <div><h3>Does it read my code?</h3>
    <p>It reads only the text of your prompt, on your own computer. Nothing is uploaded, and there is no telemetry.</p></div>
  <div><h3>Which tools does it support?</h3>
    <p>Claude Code, in the terminal and in the Claude desktop app. toben runs as a card above the message box.</p></div>
  <div><h3>What does it cost?</h3>
    <p>Nothing. toben is free and MIT-licensed. It only ever saves you tokens.</p></div>
</section>
"""

# ---------------------------------------------------------------- Docs
DOCS_NAV = [
    ("Getting started", [("install", "Install"), ("card", "Add the card"), ("use", "Use it")]),
    ("Concepts", [("tiers", "Tiers and confidence"), ("config", "Configure your tiers"),
                  ("how", "How it works"), ("privacy", "Privacy")]),
    ("Reference", [("cli", "CLI"), ("files", "Where things live"), ("uninstall", "Uninstall")]),
]
docs_nav = "".join(
    f"<div><h2>{group}</h2>"
    + "".join(f'<a href="#{i}"{ON if i == "install" else ""}>{t}</a>' for i, t in items)
    + "</div>"
    for group, items in DOCS_NAV
)
DOCS = f"""
<div class="wrap docs">
  <nav class="docs-nav" aria-label="Docs">{docs_nav}</nav>
  <article>
    <section id="install">
      <h1>Install</h1>
      <p class="notice">Want Claude to do this for you? Copy the <a href="/get-started#ask-claude">setup prompt</a>.</p>
      <p>toben has two parts: the router, a Python package, and the card, a Claude Code plugin. The router needs Python 3.11 or newer. Install it as a tool so the <code>toben</code> command is on your PATH, where Claude Code can find it:</p>
      {DOCS_ROUTER}
      <p>toben needs PyTorch. On a computer without an NVIDIA GPU, the CPU-only build is much smaller. Install it first:</p>
      {term("pip install torch --index-url https://download.pytorch.org/whl/cpu", "pip install torch --index-url https://download.pytorch.org/whl/cpu")}
    </section>

    <section id="card">
      <h2>Add the card</h2>
      <p>In Claude Code in a terminal:</p>
      {term(INSTALL_CARD, INSTALL_CARD)}
      <p>In the Claude desktop app: click <strong>+</strong> next to the message box, then <strong>Plugins</strong>, <strong>Add marketplace</strong>, enter <code>davistrash425-source/toben</code>, and add the <strong>toben</strong> plugin.</p>
      <p>If <code>toben</code> isn't on the PATH Claude Code sees, set the plugin's <code>command</code> option to the full path of the <code>toben</code> command (<code>where toben</code> on Windows, <code>which toben</code> elsewhere).</p>
    </section>

    <section id="use">
      <h2>Use it</h2>
      <ol>
        <li>Type your prompt, but don't send it yet.</li>
        <li>Press <strong>Route</strong> on the toben card. It shows the tier and model: <code>tier 1 → haiku · 96% sure</code>.</li>
        <li>Press <strong>Details</strong> to see why: the chance of each tier and the 11 scores (scope, risk, reasoning…) the pick came from.</li>
        <li>Send the prompt. It runs on that model.</li>
      </ol>
      <p>Or switch on <strong>Auto</strong> to route every prompt you send, with no button press.</p>
      <p class="small">The first route of a session starts the router, which takes a few seconds. After that a route takes about 55 ms. In a new desktop session the card appears after your first message.</p>
    </section>

    <section id="tiers">
      <h2>Tiers and confidence</h2>
      <p>Every prompt maps to one of four tiers, from fast and cheap to the strongest you have. toben picks the lowest tier where the chance that a higher one is needed stays under a threshold.</p>
      <div class="table-box"><table>
        <thead><tr><th>Tier</th><th>Name</th><th>Default model</th><th>Typical work</th></tr></thead>
        <tbody>
          <tr><td>1</td><td>Fastest</td><td><code>haiku</code></td><td>Lookups, small edits, quick questions</td></tr>
          <tr><td>2</td><td>Everyday</td><td><code>sonnet</code></td><td>Features, fixes, tests</td></tr>
          <tr><td>3</td><td>Strong</td><td><code>opus</code></td><td>Debugging across files, reviews, plans</td></tr>
          <tr><td>4</td><td>Strongest</td><td><code>fable</code></td><td>The hardest problems</td></tr>
        </tbody>
      </table></div>
    </section>

    <section id="config">
      <h2>Configure your tiers</h2>
      <p>Tiers are slots, not models. Set which model each one uses in <code>~/.toben/toben.toml</code>. Any value <code>/model</code> accepts works.</p>
      {term('''<span class='c'># ~/.toben/toben.toml</span>
threshold = 0.40   <span class='c'># optional: higher = cheaper, but more prompts go to a model that's too weak</span>

[tiers]
1 = "haiku"
2 = "sonnet"
3 = "opus"
4 = "fable"''')}
    </section>

    <section id="how">
      <h2>How it works</h2>
      {term('''prompt -> DeBERTa-v3-small encoder -> 11 scores (scope, risk, difficulty, ...)
       -> ordinal logistic regression -> P(tier 1..4)
       -> lowest tier where P(a higher tier is needed) <= threshold''')}
      <p>The card sets the model of each request in the turn you send; it doesn't change your session's model, so the model picker keeps showing your usual one.</p>
      <p>On the validation set (486 messages): tier accuracy 77.6%, under-routing 11.7% (model too weak), over-routing 10.7% (stronger than needed). English only, trained on coding prompts.</p>
    </section>

    <section id="privacy">
      <h2>Privacy</h2>
      <p>Routing runs locally; toben sends nothing anywhere. The only network call is the one-time model download from <a href="{HF}">Hugging Face</a>, pinned to one commit and checked against SHA-256 hashes in the code. Nothing downloaded is unpickled.</p>
    </section>

    <section id="cli">
      <h2>CLI</h2>
      {term('''$ toben route "fix the typo in README.md"
tier 1 -> haiku (95% confident)''')}
      <div class="table-box"><table>
        <thead><tr><th>Command</th><th>What it does</th></tr></thead>
        <tbody>
          <tr><td><code>toben route "…"</code></td><td>Route one message and print the tier and model. Add <code>--json</code> for the full result.</td></tr>
          <tr><td><code>toben download</code></td><td>Download the model now (~285 MB, once).</td></tr>
          <tr><td><code>toben where</code></td><td>Show where the model and the config live.</td></tr>
          <tr><td><code>toben serve-stdio</code></td><td>Run as a router process for the Claude Code card.</td></tr>
        </tbody>
      </table></div>
    </section>

    <section id="files">
      <h2>Where things live</h2>
      <div class="table-box"><table>
        <thead><tr><th>What</th><th>Where</th></tr></thead>
        <tbody>
          <tr><td>The <code>toben</code> command</td><td>Wherever pip, pipx or uv installs tools (<code>pip show toben</code>)</td></tr>
          <tr><td>The model</td><td><code>~/.toben/models/&lt;version&gt;/</code></td></tr>
          <tr><td>Your tier settings</td><td><code>~/.toben/toben.toml</code></td></tr>
          <tr><td>The card</td><td><code>~/.claude/plugins/</code></td></tr>
        </tbody>
      </table></div>
    </section>

    <section id="uninstall">
      <h2>Uninstall</h2>
      <p>Remove the plugin in Claude Code, run <code>pip uninstall toben</code> (or <code>pipx uninstall toben</code>), and delete <code>~/.toben</code>.</p>
    </section>

    <div class="docs-foot">
      <span class="small">Source and issues on <a href="{REPO}">GitHub</a>.</span>
      <a href="/get-started">Get started →</a>
    </div>
  </article>
</div>
"""

# ---------------------------------------------------------------- Build log
VERSIONS = [
    ("v1.1", "Nov 30", "First draft", "Sentence embeddings or TF-IDF, then logistic regression. Scored well on Claude-written messages, but couldn't say why.", "0.080*", "0.054*"),
    ("v1.2", "Dec 3", "Features you can explain", "A restart: multinomial regression on three hand-made features a person can read.", "0.348", "0.107"),
    ("v1.3", "Dec 3–5", "Tiers are ordered", "Ordinal regression, plus one threshold that turns “how cautious” into a single knob.", "0.250", "0.223"),
    ("v1.4", "Dec 6", "Borrowing NVIDIA's judgement", "Features from NVIDIA's prompt-complexity classifier.", "0.241", "0.259"),
    ("v1.5", "Dec 6", "Both together", "NVIDIA's scores and the hand-made features, nine in all.", "0.161", "0.232"),
    ("v1.6", "Dec 9", "Task types", "NVIDIA's task-type probabilities join in: 21 features.", "0.125", "0.241"),
    ("v1.7", "Dec 9", "Better hand-made features", "Log word count, is-it-a-question, scope words.", "0.116", "0.250"),
]
posts = "".join(
    f'<a class="post" href="{REPO}/blob/main/history/{v}/VERSION.md">'
    f'<span class="meta">{v} · {d}</span><h3>{t}</h3><p>{b}</p>'
    f'<span class="nums">Under-routing {u} · over-routing {o}</span></a>'
    for v, d, t, b, u, o in reversed(VERSIONS)
)
LOG = f"""
<section class="wrap page-hero">
  <h1 class="h-display">Build log</h1>
  <p class="lede">How toben got here, mistakes included: every version of the router, its data, its models and its numbers.</p>
</section>

<section class="wrap feature">
  <a href="{REPO}/blob/main/history/v2.1/VERSION.md">
    <div class="art" aria-hidden="true"><div style="height:30%"></div><div style="height:50%"></div><div class="hi" style="height:72%"></div><div style="height:92%"></div></div>
    <div class="txt">
      <span class="meta">v2.1 · Dec 12–16 · the version toben runs today</span>
      <h2>Training its own encoder</h2>
      <p>Instead of borrowing NVIDIA's idea of complexity, a DeBERTa-v3-small encoder learns 11 fields from a rubric (scope, risk, reasoning depth…), and an ordinal model reads those. The first version that keeps under-routing low <em>and</em> halves over-routing: 0.117 under, 0.107 over.</p>
      <span class="more">Read the write-up →</span>
    </div>
  </a>
</section>

<section class="wrap posts" aria-label="Earlier versions">{posts}</section>

<section class="wrap">
  <div class="cta-box">
    <div><strong>The whole road is open</strong><span>Code, data, results and models for every version, under history/ on GitHub.</span></div>
    <a class="btn btn-dark" href="{REPO}/tree/main/history">Browse history/</a>
  </div>
</section>
<p class="wrap small" style="margin:-64px auto 88px;font-size:13px;color:#6A665F">* v1.1 scored with plain argmax on the earlier dataset. v2.1 is scored on a new, bigger and harder one (486 validation messages).</p>
"""

# ---------------------------------------------------------------- About
ABOUT = """
<section class="wrap about-hero">
  <h1 class="h-display">Most of what we ask AI is easier than the model we ask it with.</h1>
  <p>Coding agents default to strong, expensive models. That's how token bills grow: a typo fix on the biggest model. toben is a small, local check that sends each prompt to the cheapest model that can handle it.</p>
</section>

<section class="values">
  <div class="wrap">
    <h2>What it stands for</h2>
    <div class="value-grid">
      <div><span class="n">01</span><h3>Local first</h3><p>The router runs on your computer. Your prompts are yours.</p></div>
      <div><span class="n">02</span><h3>You decide</h3><p>Route one prompt with a button, or switch on Auto. Pick the models for each tier yourself.</p></div>
      <div><span class="n">03</span><h3>Honest numbers</h3><p>Accuracy, misses and limits are published, not just the wins.</p></div>
    </div>
    <div class="stats">
      <div><strong>77.6%</strong><span>of held-out messages routed to the exact right tier</span></div>
      <div><strong>11.7%</strong><span>routed too low, the costly mistake, and the one we work hardest to cut</span></div>
      <div><strong>~55 ms</strong><span>per route on a laptop CPU, with a ~285 MB model</span></div>
    </div>
    <p class="small">Validation results for toben 2.1 (486 messages). English only, trained on coding prompts.</p>
  </div>
</section>

<section class="wrap story">
  <span class="kicker">How it's built</span>
  <h2>In the open, from a capstone project</h2>
  <p>toben started as a capstone project: a router that reads a coding request and picks the cheapest Claude model that can handle it. Every version, from the first draft to the model it runs today, is published with its code, results and a short write-up.</p>
  <a href="/log">Read the build log →</a>
</section>

<section class="wrap credits">
  <div>
    <strong>Credits</strong>
    <span>Training prompts include samples from LMArena's Arena Human Preference 140k and DevGPT (Xiao, Treude, Hata and Matsumoto, MSR 2024), both CC-BY-4.0.</span>
  </div>
</section>
"""

# ---------------------------------------------------------------- Get started
GET_STARTED = f"""
<section class="wrap page-hero">
  <h1 class="h-display">Get started</h1>
  <p class="lede">Hand it to Claude, or do it yourself in three steps. About two minutes either way.</p>
  <div class="banner"><span>toben 2.1 is out on PyPI. Free and MIT-licensed.</span><a href="{PYPI}">View on PyPI →</a></div>
</section>

{setup_prompt_section()}

<section class="wrap steps-wrap">
  <h2 class="steps-title">Or do it yourself</h2>
  <div class="seg" role="tablist" aria-label="Where you use Claude Code">
    <button type="button" role="tab" id="tab-term" aria-controls="panel-term" aria-selected="true">Terminal</button>
    <button type="button" role="tab" id="tab-desk" aria-controls="panel-desk" aria-selected="false">Desktop app</button>
  </div>

  <ol class="steps" id="panel-term" role="tabpanel" aria-labelledby="tab-term">
    <li><span class="num">1</span><h2>Install the router</h2>
      <code class="block">pipx install toben</code>
      <span>Or <code>uv tool install toben</code>, or <code>pip install toben</code>. Python 3.11 or newer.</span></li>
    <li><span class="num">2</span><h2>Download the model</h2>
      <code class="block">toben download</code>
      <span>About 285 MB, once. No GPU? Install the CPU build of PyTorch first (see <a href="/docs#install">Install</a>).</span></li>
    <li><span class="num">3</span><h2>Add the card</h2>
      <code class="block">/plugin install toben --marketplace davistrash425-source/toben</code>
      <span>Run it inside Claude Code. Then type a prompt and press <strong>Route</strong>, or switch on <strong>Auto</strong>.</span></li>
  </ol>

  <ol class="steps" id="panel-desk" role="tabpanel" aria-labelledby="tab-desk" hidden>
    <li><span class="num">1</span><h2>Install the router</h2>
      <code class="block">pipx install toben</code>
      <span>Or <code>uv tool install toben</code>, or <code>pip install toben</code>. Python 3.11 or newer.</span></li>
    <li><span class="num">2</span><h2>Download the model</h2>
      <code class="block">toben download</code>
      <span>About 285 MB, once. No GPU? Install the CPU build of PyTorch first (see <a href="/docs#install">Install</a>).</span></li>
    <li><span class="num">3</span><h2>Add the plugin</h2>
      <span>Click <strong>+</strong> next to the message box, then <strong>Plugins</strong>, <strong>Add marketplace</strong>, enter <code>davistrash425-source/toben</code>, and add <strong>toben</strong>. The card appears after your first message.</span></li>
  </ol>
</section>

<section class="wrap reqs">
  <div class="box">
    <div><span>Python</span><strong>3.11 or newer</strong></div>
    <div><span>Disk</span><strong>About 285 MB</strong></div>
    <div><span>GPU</span><strong>Not needed</strong></div>
    <div><span>Systems</span><strong>Windows, macOS, Linux</strong></div>
  </div>
  <p>Want the details? <a href="/docs">Read the docs</a>.</p>
</section>
"""

NOT_FOUND = """
<section class="wrap page-hero">
  <h1 class="h-display">Not found</h1>
  <p class="lede">That page doesn't exist. <a href="/">Back to the home page</a>.</p>
</section>
"""

PAGES = {
    "index.html": ("none", "", "toben picks the cheapest Claude model that can do the job, locally, before you spend a token.", HOME),
    "docs.html": ("docs", "Docs", "Install, configure and use toben, the local model router for Claude Code.", DOCS),
    "log.html": ("log", "Build log", "Every version of the toben router, from the first draft to v2.1, with its numbers.", LOG),
    "about.html": ("about", "About", "Why toben exists, what it stands for, and how well it routes.", ABOUT),
    "get-started.html": ("start", "Get started", "Install toben and add the card to Claude Code in three steps.", GET_STARTED),
    "404.html": ("none", "Not found", "Page not found.", NOT_FOUND),
}


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for name, (active, title, desc, body) in PAGES.items():
        (OUT / name).write_text(page(active, title, desc, body), encoding="utf-8")
    shutil.copy(HERE / "src" / "style.css", OUT / "style.css")
    (OUT / "favicon.svg").write_text(LOGO.replace('<svg width="22" height="22" ', '<svg xmlns="http://www.w3.org/2000/svg" '), encoding="utf-8")
    print(f"built {len(PAGES)} pages into {OUT}")


if __name__ == "__main__":
    main()
