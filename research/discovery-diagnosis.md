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

## Measured on live runs (fill in)
- Keepa finder rows per page: ?    - max rows per query: ?    - pages/min: ?    - tokens per page: ?
