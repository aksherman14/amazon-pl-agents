
## Browser access (Ali's rule, 2026-11-15)
Use only the tabs Ali keeps in the Claude tab group: Amazon, Alibaba, Keepa. Never open new tabs or navigate away.
- Amazon tab: `fetch('/s?k=…')`, `fetch('/dp/ASIN')`, `fetch('/gp/bestsellers/…')` + DOMParser.
- Alibaba tab: XMLHttpRequest to `/products/<keyword_with_underscores>.html` (server-rendered list, ~48 product IDs) and `/product-detail/_ID.html` (company, years, price tiers, images). `/trade/search` returns empty via XHR.
- Keepa tab: set `location.hash='#!product/1-ASIN'` (same page, SPA route), wait ~6 s, read text (Buy Box, sales-rank current/90d/365d, Details → Pick&Pack fee).

## No repeats + brand families (Ali, 2026-11-15)
- Before researching a candidate, run `python -m pl.registry` to list everything already sent
  (ids, proven ASINs, top ASINs). Skip anything already there. `run.py` also blocks repeats
  automatically: same id, same price-proof ASIN, or 2+ shared top-listing ASINs. Use `"resend": true` only for a deliberate update.
- Brand families live in `pl/config.py` → `BRAND_FAMILIES`. Each Telegram report shows its family
  and the products already sent in it. Current family: **Orthopedic support** (braces, hernia belts,
  SI/lumbar/posture). When two candidates are equal, prefer the one that fits an existing family.

## Agents 8–10, 14 + final verdict (Ali, 2026-11-15) — code in pl/analysis.py
- **8 New-seller opportunity**: put `listed_since` ("YYYY-MM", Keepa "Listed since") on every top listing.
  Newcomer = listed ≤18 months; "winning" = ≥300/mo. Need ≥2 winning newcomers, else WATCH.
  Missing dates = unknown = WATCH (never passes silently).
- **9 Advertising economics**: break-even ad cost per order, break-even ACoS, max CPC at 10% conversion.
  Add `costs.cpc` + `costs.cvr` when known (Ads console / keyword tools); otherwise shown as unknown.
- **10 Stress test**: price −15%, landed +20%, sales at half speed, and all three. Info, but if any single
  scenario drops margin below 12% → WATCH.
- **14 Evidence quality**: every key number gets source/date/status (verified / estimated / unknown).
  Override with `evidence: {key: {source, date, status}}`. Unknowns other than ads, returns, sellability and
  factory capability (impossible before the seller account / samples) force WATCH.
- **Preliminary compliance (now)**: fill `compliance.claims_check` (wording: "support", no treatment claims),
  `compliance.fda_class` (e.g. "Class I, 510(k)-exempt — FDA registration + listing needed"), and
  `compliance.ip_check` (USPTO trademark + design-patent search result). Missing → WATCH.
- **Definitions**: niche units = unique parent listings (`parent_asin`), last 30 days, badge estimates;
  brand share = brand units / niche units, same window. Costs now include inbound placement ($0.30),
  storage (cu ft × $1.20 × 2 mo; set `costs.package_cuft`), inspection $300 and samples $150 in cash.
- **Concept dedupe**: set a short `concept` (e.g. "inguinal hernia belt"). Same concept + same category = repeat.
  A WATCH item is re-sent only when it upgrades to REQUEST SAMPLES.
- **Telegram**: every report opens with 🟢 REQUEST SAMPLES / 🟡 WATCH, the reason, and what's unverified;
  then money, first order + cash, can a new brand win, ads, stress test, fixes, factories, competitors, evidence.
  Both REQUEST SAMPLES and WATCH are sent; REJECT only appears in the end-of-scan summary.


## Ali spec 2026-11-15 (supersedes earlier thresholds) — full text: research/spec-2026-11-15.md
- Demand: **main list ≥1,000 est. units/mo per competing listing; ≥2 independent brands at that level.**
  **Secondary watchlist 500–999/mo**, only with margin ≥35%, new-brand traction and differentiation (else REJECT).
  The old "niche ≥3,000/mo" rule is retired. Competitor sales = evidence of demand, not our forecast.
- **No daily quota.** Never lower standards to produce Telegram messages.
- Discovery is systematic and resumable — see agents/01_scout.md, pl/coverage.py, tools/sweep.py.
- No-repeat: ASIN, parent ASIN, concept, and same supplier product (pl/productdb.py + pl/registry.py).
  Duplicates are skipped without stopping; meaningful changes go to reports/updates/ (not resent).
- Report fields to fill (Stage B): `customer`, `differentiation` (why buyers pick ours — required),
  `amazon.main_rank {category, rank}`, `amazon.amazon_retail`, per listing `units_scope`, `parent_asin`,
  `listed_since`; complaints: `type` (defect|isolated|shipping), `sample_size`, `manufacturable`,
  `added_cost` (only if quoted), `sample_test`; suppliers: `price_type` (advertised|quoted), `sample_cost`,
  `lead_days`, `capability_evidence`, `test_reports`, `customization`, `packaging`, `quote_date`, `terms`;
  bundle items: `why`, `unit_cost`, `packaging`, `inventory`, `policy`; `brand_fit {same_customer,
  same_use, separate_brand, note}`; `risks`; `compliance.claims_check / fda_class / ip_check`.
- Suppliers are "candidates", never "verified manufacturers", until samples/inspection prove capability.
  Unknown stays unknown — never invent quotes, certificates or verification.
- Profit shows before/after ads, formulas, low/base/high OUR sales (assumptions), reorder day + cash.
  Costs not quoted → report says ESTIMATE. Eligibility stays PENDING until Seller Central checks it.


## Change control (Ali, 2026-11-15)
No change to code, thresholds, rules, prompts or schedules without Ali's explicit approval in chat.
The auditor (agents/20_auditor.md, tools/audit.py) proposes; Ali approves by number. Run it at the end of every session.
Wholesale: always check the brand's own website first (agent 18); rank leads by approval likelihood (agent 19).

- (Ali approved 2026-11-16) Price-stability fails a product only when the price-basis (proof) listing moves; other competitors' moves are warnings.

## Ali, 2026-11-16 16:08 (overrides earlier "ask first" for research output)
- Don't stop, don't ask approval for sharing: share any promising product; Ali makes the buy/no-buy decision.
  Near misses go out as 🟠 NEAR MISS with the failed rules listed (`"share_anyway": true` in the report).
- Battery/electric products allowed if they can carry UL/FCC (and UN38.3 for lithium) — flag the paperwork.
- Code/threshold changes still recorded in research/proposals; data/report sharing needs no approval.

## Rule update — Ali, 2026-11-21
- **Nothing over 2 lb (907 g).** Sourcing and shipping get expensive. Every report records `weight_g`; anything heavier fails and is never shared, near miss or not. Scout skips heavy items at the first look (Amazon "Item Weight").
- **Improvement first.** For each candidate, read the 1–3★ reviews / "Customers say" of the top 3–5 listings and write the concrete fix (what to change, can the factory make it, how to test the sample). A near miss with no fixable complaint is not shared. The Telegram report now opens with "🛠 WHAT WE IMPROVE" right after the headline.
