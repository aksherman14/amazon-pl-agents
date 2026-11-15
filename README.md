# Private-label product agents

Finds Amazon US private-label products to source from real Alibaba manufacturers,
improve from customer complaints, and sends **one Telegram message per GO product**.

## Flow
1. Agents (`agents/*.md`) research in Chrome: Amazon + Keepa, Seller Central, Alibaba, 1688.
2. Each product becomes a JSON file in `reports/queue/` (schema: `schema.example.json`).
3. `run.py` applies every gate in `pl/config.py` — restrictions, halal/compliance, private-label only,
   price/rank/seller stability (12-mo median, 30-day swings, rank spikes, seller growth),
   unsolved fixable complaint, ≥2 verified manufacturers, margin/ROI — and sizes the first order.
4. Only GO products go to Telegram, plus one summary of rejects.
   Pushing to `reports/queue/` triggers the GitHub Action that sends them.

## Setup
- Repo secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
- Local: `python run.py --dry-run` prints messages; `python -m pytest -q` runs tests.
