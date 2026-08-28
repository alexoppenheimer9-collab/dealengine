# Deal Engine — Version 0.1

A working acquisition-underwriting prototype: enter or load a deal, get a full
underwriting analysis, a 100-point deal score against your investment
criteria, rules-based risk flags, broker questions, a recommended offer, and
a downloadable investment memo.

## Quickstart (run it yourself, 2 minutes)

```bash
pip install -r requirements.txt
streamlit run app.py
```

This opens the app in your browser at `http://localhost:8501`. That's it —
no database setup, no accounts.

## Letting clients use it

You have two options, from least to most effort:

### Option A — Send them this folder, they run it locally
Anyone with Python installed can run the two commands above. Good for a
technical client or an internal team, not ideal for a non-technical client.

### Option B — Deploy it for free, send them a link (recommended)
1. Create a free GitHub account and a new repository.
2. Push this folder to that repository (drag-and-drop upload works fine on
   github.com if you don't want to use git directly).
3. Go to **[share.streamlit.io](https://share.streamlit.io)**, sign in with
   GitHub, click "New app", point it at your repo and `app.py`.
4. Streamlit Community Cloud builds and hosts it for free. You get a URL like
   `https://your-app-name.streamlit.app` — send that to clients. They open it
   in a browser, no install, no Python, nothing to set up on their end.

(There are paid options too — Streamlit Cloud "Teams", Render, Railway,
Fly.io — worth it once you want a custom domain, password protection, or
guaranteed uptime. Free tier is fine for testing with a handful of clients.)

## Using the app

1. **Sidebar**: load a sample deal or one of six stress-test scenarios
   (strong deal, marginal deal, distressed deal, all-cash, over-leveraged,
   outside-the-box) as a starting point, or start blank. Set your investment
   box (min IRR, min DSCR, max LTV, unit/price range) here too.
2. **Property / Revenue & Expenses / Financing / Case Assumptions tabs**:
   edit every input. Broker and Investor financing assumptions are kept
   separate on purpose — the broker's assumed loan terms rarely match what
   your investor will actually get.
3. Click **Run Analysis**.
4. **Dashboard tab**: deal score and verdict (PURSUE / WATCH / PASS), key
   metrics, score breakdown, broker-case-vs-your-case comparison, a 5-year
   projection table, rules-based risk flags, auto-generated broker
   questions, a recommended offer price, and a **Download Investment Memo**
   button (Markdown file).

## What's real vs. what's a placeholder

**Real and tested:**
- All underwriting math (NOI, DSCR, IRR, equity multiple, cash-on-cash,
  amortization) — cross-checked against `numpy_financial` in
  `tests/test_underwriting.py` (12 tests, all passing).
- Rules-based risk flags and the 100-point scoring engine — stress-tested
  against 6 deliberately different deals in `run_scenarios.py`, confirming
  scoring actually differentiates a strong deal from a distressed one, flags
  over-leverage, and catches deals outside your investment box.
- The full Streamlit UI, wired to the same tested engine underneath.

**Placeholder / not yet built:**
- **OM extraction**: there's a file uploader for the OM PDF, but it doesn't
  extract numbers yet — you still enter them manually using the OM as your
  reference. This is the natural next build (PDF/OCR → LLM structured
  extraction → auto-fill the form).
- **Market comps**: the "market $/unit benchmark" and rent-growth benchmarks
  used in scoring/flags are manual inputs, not pulled from a real comp
  database.
- **Persistence**: nothing is saved between sessions yet — each analysis is
  in-memory only. No accounts, no deal history, no SQLite (as specified for
  a later version).

## File structure

```
app.py              Streamlit UI (thin layer, imports app_logic + engine)
app_logic.py         Form-state <-> deal-object logic + memo generation (testable, no Streamlit dependency)
deal_model.py        Data model: Property, Revenue, Expenses, Financing, InvestmentBox, Deal
underwriting.py       Pure-math underwriting engine (NOI, DSCR, IRR, equity multiple)
break_the_deal.py     Rules-based risk flags
scoring.py            100-point deal score, gated against an InvestmentBox
broker_questions.py   Generates broker questions from detected flags
scenarios.py          6 contrasting sample deals for testing/demo
main.py               CLI entry point + shared analyze_deal() pipeline
run_scenarios.py       Stress-test runner (prints comparison table + sanity checks)
tests/test_underwriting.py   12 hand-verified math tests
requirements.txt
```

## Next build priorities

1. **OM extraction** — biggest unlock. Upload a real OM, get the form
   auto-filled with page citations.
2. **PDF memo export** (not just Markdown) — nicer for sending to investors.
3. **Persistence** — save analyzed deals so a client can come back to them.
