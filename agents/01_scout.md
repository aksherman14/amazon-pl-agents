# 1. Scout — systematic, resumable discovery (Ali spec 2026-11-15)

Two stages. Stage A is cheap and wide (target 100k–300k ASINs per sweep); Stage B is the full analysis
(agents 2–14) and only runs on niches that survive Stage A.

## Stage A loop (existing Keepa tab only — never open/navigate other tabs)
1. `python tools/sweep.py init` (once; keeps existing progress).
2. `python tools/sweep.py next` → task {cid, seg, root, lo, hi, price, page}.
3. In the Keepa tab: `eval(localStorage.kfSweep)` (store tools/keepa_finder.js there on first run), then
   `await kfPage(task)` → write `{"task": task, "result": <output>}` to /tmp/page.json.
4. `python tools/sweep.py ingest /tmp/page.json` — screens rows, dedupes (ASIN / parent / concept),
   checkpoints the page. Capped result → segment auto-splits by price band.
5. Repeat 2–4. Commit research/coverage.json + research/db/ every ~20 pages.
6. On runtime / token / provider limit: `python tools/sweep.py limit "<what>"`, `python tools/sweep.py pause "<why>"`,
   commit. The next run resumes at the exact page.
7. End of run: `python tools/sweep.py report` → queues the run summary for Telegram.

Rank segments per root category: 1–100, 101–500, 501–1,000, 1,001–2,500, 2,501–5,000, 5,001–10,000,
plus "sales" discovery (rank >10,000 with est. sales ≥500/mo) where Keepa supports it — if not, the
coverage map records it as a limitation. Never claim full Amazon coverage.

## Stage A screen (pl/screen.py)
- Excluded: food, drink, clothing, alcohol-related; big brands (config BIG_BRANDS); Amazon Retail selling.
- Price $20–60, pre-screen weight ≤900 g.
- **Main**: ≥1,000 est. units/mo per listing. **Secondary**: 500–999. Below 500 → out.
- Rank never implies sales: no sales estimate → `needs_data` (not passed).
- Record units_scope (parent / child / ASIN) and source; "1,000+ bought" is a lower-bound estimate.

## Stage B selection
`python tools/sweep.py niches 30` → concepts ranked main → watch, by how many independent brands hold the
tier (need ≥2). For each, search Amazon for the competing set, then run agents 2–14 and pl/gates.py.

No daily quota. Do not lower standards to produce messages.


## v2 procedure (live since 2026-11-16) — use this, not the v1 loop above
The browser tool returns only ~1 KB per call, so Stage A runs INSIDE Ali's Keepa tab:
1. Keepa tab: paste `tools/keepa_sweep2.paste.js` with javascript_tool (Keepa's CSP blocks eval, so the code
   must be pasted each time the tab reloads). It restores state from IndexedDB "swdb" and resumes.
2. Poll `sw.status()` every ~10–15 min. If the page shows "Request failed - no connection (dropped)" or
   `needReload` is true: `window.__swStop=true; location.reload()`, wait ~10 s, paste again.
3. Results: `sw.niches(offset, n, onlyPass)` (≤1 KB per call — page through). Pass = ≥2 brands at 1,000+/mo
   (or 500+ secondary), top brand ≤40%, ≥3 listings <500 reviews, ≥2 newcomer brands (≤18 mo, 300+/mo),
   not seasonal, median FBA fee ≤22% of price. Supplements/OTC/oral care, alcohol/haram, big brands,
   Amazon Retail and hazmat are screened out.
4. Stage B on passing niches: Amazon tab (`eval(localStorage.pl_helpers)`, srch/det), Alibaba tab
   (`eval(localStorage.ali2)`, aliIds/aliDet ≥2.5 s apart), then pl/gates.py → reports/queue.
Measured limits: ~0.3–4.6 rows/s (Keepa throttles), drops every 15–60 min, quota ≈0.4%/100 rows (+5%/h).
