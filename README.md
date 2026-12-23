![Private-Label Product Agents](.github/assets/banner.webp)

# Private-Label Product Agents

[![tests](https://github.com/aksherman14/amazon-pl-agents/actions/workflows/tests.yml/badge.svg)](https://github.com/aksherman14/amazon-pl-agents/actions/workflows/tests.yml) ![Agents](https://img.shields.io/badge/agents-17-14213D) ![Decisions](https://img.shields.io/badge/decisions-plain%20Python-FFB627)

![Python](https://img.shields.io/badge/Python-3.12-14213D?logo=python&logoColor=white) ![Actions](https://img.shields.io/badge/GitHub%20Actions-automated-14213D?logo=githubactions&logoColor=white) ![Telegram](https://img.shields.io/badge/Telegram-reports-FFB627?logo=telegram&logoColor=white)

Finds Amazon US private-label products worth sourcing from verified manufacturers and improving based on real customer complaints. It sends **one Telegram message per product that passes**.

## At a glance

| | |
|---|---|
| **The problem** | Most product ideas lose money once every fee, fault and ad is counted. |
| **What this does** | Finds products, reads their complaints, vets factories and adds up every cost. |
| **The team** | 17 agents: 13 run by Claude, 4 written as code |
| **What keeps it safe** | Plain code makes the go or no-go decision. An unverified number fails. |
| **Who decides** | The owner chooses what to buy. |
| **Proof** | Decision rules covered by automated tests |

![Seventeen agents in five groups: find, improve, analyze, wholesale and oversee](.github/assets/agents.webp)

## The production run

```mermaid
flowchart TD
    SC[Scout] --> F[Filter] --> RS[Restrictions]
    RS --> CM[Complaint miner] --> SO[Sourcer] --> BU[Bundle] --> PR[Profit]
    PR --> Q[(Product file<br/>in the queue)]
    BS[Brand scout] --> BA[Brand access] --> WP[Wholesale profit]
    WP --> WS[Wholesale sourcer] --> AP[Brand approval]
    AP --> Q
    Q --> T{{Tests}}
    T -->|pass| AN[Four analysis agents<br/>new sellers, ads, stress, evidence]
    T -->|fail| ST[Nothing is sent]
    AN --> G{{Go or no-go gates}}
    G -->|pass| TG[Telegram message]
    G -->|fail| RJ[Rejects summary]
    TG --> O[Owner decides]
    TG --> AR[(Archive)]
    AR --> AU[Auditor]
    RJ --> AU
    AU -->|numbered proposals| O
```

1. **Research.** Agents work in Chrome across Amazon, Keepa, Seller Central, Alibaba and 1688. Each one fills its part of one product file.
2. **Queue.** The finished file goes to `reports/queue/`, which starts the GitHub Action.
3. **Decide.** Tests run first. Then `run.py` applies every gate in `pl/config.py` and sizes the first order.
4. **Report.** Approved products go to Telegram, one message each, with one summary of rejects.

A number that can't be verified stays empty, and an empty number fails its gate. [Every step, gate and failure in detail](docs/workflow.md)

## The agents

Seventeen in total: Claude runs 13, and 4 are written in Python. Plain Python also makes the go or no-go decision.

**Private-label track**

| Agent | Role | Rule it can't break | Details |
|---|---|---|---|
| [Scout](.claude/agents/scout.md) | Sweeps Amazon categories and keeps the niches worth a full analysis | Skip anything already sent | [full instructions](agents/01_scout.md) |
| [Filter](.claude/agents/filter.md) | Rejects big brands, restricted or non-halal products and patent risks | Unclear means no | [full instructions](agents/02_filter.md) |
| [Restrictions](.claude/agents/restrictions.md) | Checks in Seller Central whether the product can be listed | Look only | [full instructions](agents/07_restrictions.md) |
| [Complaint miner](.claude/agents/complaint-miner.md) | Reads negative reviews and finds problems a factory can fix | Every complaint needs review links | [full instructions](agents/03_complaints.md) |
| [Sourcer](.claude/agents/sourcer.md) | Finds audited manufacturers and screens out trading companies | Never message a supplier | [full instructions](agents/04_sourcer.md) |
| [Bundle](.claude/agents/bundle.md) | Looks for an item that raises the value of the listing | "None" is a valid answer | [full instructions](agents/05_bundle.md) |
| [Profit](.claude/agents/profit.md) | Gathers fees, freight and duty for the margin and first order | Never invent a cost | [full instructions](agents/06_profit.md) |

**Analysis, written as code**

| # | Agent | Role | Rule it can't break |
|---|---|---|---|
| 8 | [New-seller opportunity](pl/analysis.py) | Checks whether new brands already win in this niche | A missing launch date counts as unknown |
| 9 | [Advertising economics](pl/analysis.py) | Finds the break-even ad cost for each order and click | Unknown ad prices are shown as unknown |
| 10 | [Stress test](pl/analysis.py) | Tries a lower price, higher costs and slower sales | Too thin a margin in any case means wait |
| 14 | [Evidence quality](pl/analysis.py) | Labels every number verified, estimated or unknown | Key unknowns block a buy signal |

**Wholesale track**

| Agent | Role | Rule it can't break | Details |
|---|---|---|---|
| [Brand scout](.claude/agents/brand-scout.md) | Finds existing brands that allow resellers | Skip brands that report resellers | [full instructions](agents/15_wholesale_scout.md) |
| [Brand access](.claude/agents/brand-access.md) | Checks whether approval is needed to sell a brand | Never apply for approval | [full instructions](agents/16_brand_access.md) |
| [Wholesale profit](.claude/agents/wholesale-profit.md) | Works out the highest price worth paying a distributor | Never invent a cost | [full instructions](agents/17_wholesale_profit.md) |
| [Wholesale sourcer](.claude/agents/wholesale-sourcer.md) | Finds authorized distributors, starting with the brand's own site | Never contact a distributor | [full instructions](agents/18_wholesale_sourcer.md) |
| [Brand approval](.claude/agents/brand-approval.md) | Scores how likely each brand is to approve the account | Say that a score is an estimate | [full instructions](agents/19_ungating.md) |

**Oversight**

| Agent | Role | Rule it can't break | Details |
|---|---|---|---|
| [Auditor](.claude/agents/auditor.md) | Reviews each session for mistakes and proposes improvements | Never change code or rules without approval | [full instructions](agents/20_auditor.md) |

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
