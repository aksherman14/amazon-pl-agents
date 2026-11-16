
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
