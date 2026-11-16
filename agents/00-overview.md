
## Browser access (Ali's rule, 2026-11-15)
Use only the tabs Ali keeps in the Claude tab group: Amazon, Alibaba, Keepa. Never open new tabs or navigate away.
- Amazon tab: `fetch('/s?k=…')`, `fetch('/dp/ASIN')`, `fetch('/gp/bestsellers/…')` + DOMParser.
- Alibaba tab: XMLHttpRequest to `/products/<keyword_with_underscores>.html` (server-rendered list, ~48 product IDs) and `/product-detail/_ID.html` (company, years, price tiers, images). `/trade/search` returns empty via XHR.
- Keepa tab: set `location.hash='#!product/1-ASIN'` (same page, SPA route), wait ~6 s, read text (Buy Box, sales-rank current/90d/365d, Details → Pick&Pack fee).
