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
