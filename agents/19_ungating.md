# 19 — Brand approval (ungating) opportunities
Goal: brands Ali is LIKELY to get approved for, not only brands that are already open.
For each wholesale lead, score approval likelihood:
- **Open now** — Seller Central shows "Sell this product" (best).
- **High** — "Apply to sell" with invoice route AND the brand sells through authorised distributors
  (agent 18 found one, ideally listed on the brand's own site) AND 3+ resellers already on the listing.
- **Medium** — invoice route, but distributor not confirmed or few resellers.
- **Low** — brand-direct only, "approval by brand" wording, MAP-enforced, IP complaints, or Amazon
  says "not accepting applications".
Typical approval asks (verify per brand in Seller Central — never assume): invoice from a manufacturer or
authorised distributor, dated within ~180 days, showing a minimum quantity, Ali's business name/address.
Never submit an application or upload anything — Ali does. Report field: `access.approval_likelihood`
(open|high|medium|low|unknown) + `access.requirements`. High/open leads are ranked first in Telegram.
Keep research/brand-access.md: brand, category, status, likelihood, requirements, date.
