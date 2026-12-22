![Private-Label Product Agents](.github/assets/banner.webp)

# Private-Label Product Agents

![Python](https://img.shields.io/badge/Python-3.12-14213D?logo=python&logoColor=white) ![Actions](https://img.shields.io/badge/GitHub%20Actions-automated-14213D?logo=githubactions&logoColor=white) ![Telegram](https://img.shields.io/badge/Telegram-reports-FFB627?logo=telegram&logoColor=white)

Finds Amazon US private-label products worth sourcing from verified manufacturers and improving based on real customer complaints. It sends **one Telegram message per product that passes**.

## How it works

```mermaid
flowchart TD
    A[Find<br/>Scout · Filter · Restrictions] --> B[Improve and source<br/>Complaints · Sourcer · Bundle]
    B --> P[Price<br/>Profit]
    P --> G{{Go / no-go gates}}
    G -->|pass| T[Telegram message]
    G -->|fail| X[Rejects summary]
```

1. **Research.** Agents (`agents/*.md`) work in Chrome across Amazon, Keepa, Seller Central, Alibaba and 1688.
2. **Record.** Each product becomes a JSON file in `reports/queue/` (schema: `schema.example.json`).
3. **Decide.** `run.py` applies every gate in `pl/config.py` and sizes the first order.
4. **Report.** Only approved products go to Telegram, plus one summary of rejects. Pushing to `reports/queue/` triggers the GitHub Action that sends them.

A number that can't be verified stays empty, and an empty number fails its gate.

## The AI agents

Each agent is a written role in [`agents/`](agents) with one job, its own sources and a strict output format. Claude runs them, and plain Python makes the final go / no-go decision.

**Private-label track**

| Agent | Job |
|---|---|
| [Scout](agents/01_scout.md) | Sweeps Amazon categories through Keepa and keeps the niches worth a full analysis |
| [Filter](agents/02_filter.md) | Rejects big brands, restricted or non-halal products and patent risks |
| [Restrictions](agents/07_restrictions.md) | Checks in Seller Central whether the product can be listed |
| [Complaint miner](agents/03_complaints.md) | Reads negative reviews and finds problems a factory can fix |
| [Sourcer](agents/04_sourcer.md) | Finds audited manufacturers and screens out trading companies |
| [Bundle](agents/05_bundle.md) | Looks for a complementary item that raises the value of the listing |
| [Profit](agents/06_profit.md) | Gathers fees, freight and duty for the margin and first-order math |

**Wholesale track**

| Agent | Job |
|---|---|
| [Brand scout](agents/15_wholesale_scout.md) | Finds existing brands that allow resellers |
| [Brand access](agents/16_brand_access.md) | Checks whether approval is needed to sell a brand |
| [Wholesale profit](agents/17_wholesale_profit.md) | Works out the highest price worth paying a distributor |
| [Wholesale sourcer](agents/18_wholesale_sourcer.md) | Finds authorized distributors |
| [Brand approval](agents/19_ungating.md) | Scores how likely each brand is to approve the account |

**Oversight**

| Agent | Job |
|---|---|
| [Auditor](agents/20_auditor.md) | Reviews each session for mistakes and proposes improvements. It can't change code or rules without approval. |

**Guardrails:** agents are read-only, never message suppliers, and never invent a number.

## What the gates check

| Gate | Looks at |
|---|---|
| Compliance | Category restrictions, halal and safety requirements |
| Stability | 12-month median price, 30-day swings, rank spikes, seller growth |
| Opportunity | A fixable complaint that competitors haven't solved |
| Supply | At least two verified manufacturers |
| Profit | Margin and return on investment after fees, duty and ads |

## Repo layout

| Path | What it holds |
|---|---|
| `agents/` | Instructions for each research agent |
| `pl/` | Gates, profit math, Keepa analysis, Telegram |
| `reports/` | Queue, sent reports and removed products |
| `research/` | Working research files |
| `tools/` | Research and audit helpers |
| `tests/` | Pytest suite |

## Setup

- **Repo secrets:** `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. The existing-brands chat also uses `TELEGRAM_EX_BRANDS_BOT_TOKEN` and `TELEGRAM_EX_BRANDS_CHAT_ID`.
- **Preview messages without sending:** `python run.py --dry-run`
- **Run the tests:** `python -m pytest -q`
