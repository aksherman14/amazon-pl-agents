# From category sweep to a Telegram message

One product file moves down the line. Each agent fills its own part, and the first failed gate stops it.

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

## Step by step

| Step | Starts when | Who | Produces | Gate to pass |
|---|---|---|---|---|
| 1. Find | The owner starts a session | Scout, Filter, Restrictions | A product worth studying | Demand, brand, patent and listing rules |
| 2. Improve | The product can be sold | Complaint miner | A fix a factory can make | At least one fixable complaint that rivals haven't solved |
| 3. Source | There is a fix | Sourcer, Bundle | Manufacturers, and an extra item if it helps | At least two manufacturers, with proof of what they make |
| 4. Price | There are quotes or listed prices | Profit | Every cost, with its source | No empty number |
| 5. Decide | A file lands in the queue | Four analysis agents and `run.py`, on GitHub Actions | Verdict and first order size | Tests pass, then every gate passes |
| 6. Report | The verdict is ready | Telegram | One message per product | Not sent before |
| 7. Audit | The session ends | Auditor | Numbered proposals | The owner approves by number |

## When something goes wrong

| What happens | Response |
|---|---|
| Tests fail | Nothing is sent until they pass. |
| A number can't be verified | It stays empty and the product fails that gate. |
| A product was already sent | It is skipped, unless its verdict improved. |
| A near miss looks promising | It can be shared, clearly marked, with the rules it failed. |
| A rule seems wrong | The auditor proposes a change. It waits for approval. |

## What only a person can do

- Decide what to buy.
- Contact suppliers and distributors.
- Request brand or category approval.
- Approve any change to rules, code or schedules.

## Run it

Open the repo in Claude Code and ask for an agent by name, for example *"Use complaint-miner on this product file."*

```bash
python run.py --dry-run     # print the messages, send nothing
python -m pytest -q
```
