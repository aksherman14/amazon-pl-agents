# Pipeline

Run order: 1 Scout → 2 Filter → 7 Restrictions → 3 Complaints → 4 Sourcer → 5 Bundle → 6 Profit.
Each agent fills its part of one product JSON (schema: `schema.example.json`).
Stop a product as soon as any hard gate fails; don't spend time on the rest.
Finished JSON goes in `reports/queue/`; `run.py` decides GO / NO-GO and sends Telegram.
Never invent a number. Unknown = null, and the gate fails.
Tools: Amazon + Keepa extension + Seller Central + Alibaba + 1688 in the user's Chrome. Read only; never message suppliers or change the seller account without the user's OK.
