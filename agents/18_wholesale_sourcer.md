# 18 — Wholesale sourcer: where Ali can buy the brand
For every wholesale lead, find AUTHORISED sources (an invoice from them is what unlocks gated brands):
1. **Always check the brand's own website first** (WebFetch / in-page fetch, read-only): "wholesale", "become a retailer/dealer/stockist", "where to buy", "distributors" pages,
   contact form or wholesale email. Note MOQ / opening order if published.
2. Authorised distributors the brand names, or that list the brand in their catalogs
   (food: e.g. KeHE, UNFI and regional specialty distributors; other categories: category distributors).
3. Brand-approved B2B marketplaces (e.g. Faire) when the brand is listed there.
4. Trade-show exhibitor lists for the category (brands meeting new retailers).
Record per source: name, url, type (brand-direct | distributor | b2b-marketplace), authorised: yes/unknown,
MOQ/opening order, published price list (yes/no), requirements (resale certificate, EIN, storefront),
and "what to ask" (Amazon resale allowed? MAP policy? invoice suitable for ungating?).
Rules: no liquidators, retail arbitrage or unknown resellers (counterfeit/IP risk, invoices rejected by Amazon).
Never contact anyone — links + questions only; Ali reaches out. Unknown stays unknown.
JSON: `suppliers: [ {name,url,type,authorised,moq,price_list,requirements,ask} ]` (old `supplier` still works).
