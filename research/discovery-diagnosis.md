# Why discovery stopped after a few thousand products (2026-11-15)

Finding (from inspecting the repo and how the runs actually worked):
1. **No discovery code existed.** `agents/01_scout.md` was instructions only; the scout was me running
   keyword searches and Keepa Product Finder by hand in the browser tab. Nothing enumerated categories.
2. **Query design.** Keyword searches ("brace", "holder"…) and a few finder filters return hundreds of rows
   each, heavily overlapping. Coverage depended on which words I thought of.
3. **No pagination loop.** I read 1–3 grid pages per finder query, not all pages.
4. **No persistence.** Nothing recorded which categories/pages were done, so each session restarted from zero
   and a stop (context/runtime) lost the position.
5. **Runtime/context limit** of a single conversation ended each sweep.
6. **Not the cause:** no hardcoded product limit in code; Keepa tokens were ~30% used (not exhausted).
7. **Unmeasured:** Keepa Product Finder's per-query result cap in the web UI. The new sweep detects a cap and
   splits the segment by price band. Record the measured cap here on the first live run.
Also: Alibaba throttles fast requests (slider) — Stage B only, ≥2.5 s spacing.

Fix implemented: pl/coverage.py (persistent map, rank segments 1–100 … 5,001–10,000 + sales-based discovery
>10,000), tools/keepa_finder.js (one finder page in the existing Keepa tab), tools/sweep.py (next / ingest /
pause / report), pl/productdb.py (every ASIN with status + reason), pl/screen.py (cheap Stage A screen).

## Measured on live run 2026-11-16
- Keepa Product Finder shows at most **10,000 rows per query** (grid total caps at 10,000) → split segments by price.
- Grid is an ag-grid *infinite* model: rows load in blocks only when scrolled into view; page size can be set to 1,000.
  Reliable loading = ensureIndexVisible every 20 rows and wait until the row has data (288 rows in ~4 s).
- Each row carries the full Keepa product object: monthlySold, listedSince, parentAsin, packageWeight, fbaFees,
  availabilityAmazon, categoryTree, COUNT_REVIEWS_current, BUY_BOX_SHIPPING_current (cents).
- Server-side filters that work: rootCategory, SALES_current, monthlySold (≥), BUY_BOX_SHIPPING_current ($), packageWeight (g).
- **The browser tool returns only ~1 KB per call** → rows cannot be shipped out. Screening, dedupe and niche
  grouping therefore run IN the Keepa tab (tools/keepa_sweep2.js, state in localStorage "sw2"); only niche results
  come back. Full candidate rows stay in Ali's browser storage; the repo keeps niches, coverage and Stage B records.
- Coverage meaning: each segment = every product Keepa ranks in that range for the root; Keepa applies the hard
  filters (≥500/mo, $20–60, ≤900 g) server-side, we screen every survivor.
