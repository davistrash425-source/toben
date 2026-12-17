# Token Manager: model router demo (MVP). Written by Claude at David's request.
# Run locally from build/option-8/:
#     .venv\Scripts\streamlit.exe run app.py
import time

import streamlit as st

from router8.encoder_router import MAX_CHARS, EncoderRouter

RATE_LIMIT = 20          # requests per visitor...
RATE_WINDOW = 60         # ...per this many seconds

FIELD_QUESTIONS = {
    "scope": "How big is the thing being built, changed or designed?",
    "ambiguity": "How much of what 'done' means is left open?",
    "investigation": "How much must be hunted down before knowing what to do?",
    "reasoning_depth": "How subtle is the thinking a correct answer needs?",
    "planning": "How much design and ordering is needed before acting?",
    "context_needed": "How much existing material must be read and understood?",
    "domain_expertise": "How specialised is the knowledge that must be applied?",
    "risk": "How costly would a wrong or careless result be?",
    "hard_to_verify": "How easily could a wrong result pass a normal check?",
    "scale": "How large is the load, data or organisation the result must work for?",
    "difficulty": "Overall, how hard is it?",
}

TIERS = {
    1: ("Haiku", "quick, cheap: lookups, small edits, simple questions"),
    2: ("Sonnet", "everyday coding: features, fixes, tests"),
    3: ("Opus", "multi-step work: debugging across files, reviews, plans"),
    4: ("Fable", "the hardest work: big builds, migrations, system design"),
}

EXAMPLES = [
    "fix the typo in the README",
    "write a function that parses dates in 3 formats and add tests for it",
    "the checkout page randomly logs users out, find out why and fix it",
    "migrate our monolith auth service to OAuth2 across 12 microservices with zero downtime",
]

st.set_page_config(page_title="Token Manager: model router", page_icon="🧭", layout="centered")


@st.cache_resource(show_spinner="Loading the router model...")
def get_router():
    return EncoderRouter()


def allowed():
    """Simple per-visitor rate limit: at most RATE_LIMIT requests per RATE_WINDOW seconds."""
    now = time.time()
    recent = [t for t in st.session_state.get("calls", []) if now - t < RATE_WINDOW]
    if len(recent) >= RATE_LIMIT:
        st.session_state["calls"] = recent
        return False
    st.session_state["calls"] = recent + [now]
    return True


st.title("🧭 Token Manager: model router")
st.write(
    "Paste the **first message** of a coding session. The router picks the cheapest Claude tier "
    "that can handle it, so you don't pay for a stronger model than the task needs."
)

with st.expander("How it works"):
    st.markdown(
        "1. A fine-tuned **DeBERTa-v3-small** encoder reads the message and scores it on **11 rubric "
        "fields** (scope, risk, ambiguity, ...), each 1 to 5. It learned these scores from a teacher "
        "model (Claude Opus) on about 2,700 labelled coding requests.\n"
        "2. An **ordinal logistic regression** turns the 11 scores into a tier, 1 (Haiku) to 4 (Fable).\n"
        "3. A safety rule moves up a tier while there's more than a 40% chance the task needs a "
        "stronger model, because under-routing (too weak a model) costs more than over-routing.\n\n"
        "On held-out messages: tier accuracy 0.78, too weak 11.7% of the time, too strong 10.7%."
    )

if "message" not in st.session_state:
    st.session_state["message"] = ""

st.caption("Try an example:")
cols = st.columns(len(EXAMPLES))
for col, ex in zip(cols, EXAMPLES):
    if col.button(ex[:28] + "...", use_container_width=True, help=ex):
        st.session_state["message"] = ex

message = st.text_area("Your message", key="message", height=140, max_chars=MAX_CHARS,
                       placeholder="e.g. add input validation to the signup form")

if st.button("Route it", type="primary"):
    if not message.strip():
        st.warning("Type a message first.")
    elif not allowed():
        st.error(f"Too many requests: the limit is {RATE_LIMIT} per {RATE_WINDOW} seconds. Wait a moment.")
    else:
        try:
            result = get_router().route(message)
        except ValueError as e:
            st.error(f"Can't route that message: {e}")
        except Exception:
            st.error("Something went wrong while routing. Please try again.")
        else:
            name, blurb = TIERS[result.tier]
            st.subheader(f"Tier {result.tier}: {name}")
            st.write(blurb)

            c1, c2 = st.columns(2)
            c1.metric("Recommended model", name)
            c2.metric("Confidence", f"{result.confidence:.0%}")
            if result.confidence < 0.5:
                st.info("Low confidence: this message sits between tiers. The router leaned to the safer side.")

            st.markdown("**Probability of each tier**")
            st.bar_chart({TIERS[t][0]: p for t, p in zip(range(1, 5), result.tier_probs)}, horizontal=True)

            st.markdown("**Why: the 11 field scores** (1 = low, 5 = high)")
            st.dataframe(
                [{"field": f, "score": round(s, 1), "question": FIELD_QUESTIONS[f]} for f, s in result.fields.items()],
                hide_index=True,
                height=36 * (len(result.fields) + 1) + 3,
                use_container_width=True,
                column_config={"score": st.column_config.ProgressColumn("score", min_value=1, max_value=5, format="%.1f")},
            )

st.divider()
st.caption(
    "Capstone project (V1 targets Claude Code, Codex and OpenCode). The router is one of three parts; "
    "a session monitor and an orchestrator are planned. Messages you type are not stored."
)
