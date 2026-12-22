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
