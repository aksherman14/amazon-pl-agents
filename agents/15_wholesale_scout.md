# 15 — Wholesale brand scout (runs alongside the private-label scout)
Goal: existing brands Ali can buy from the brand or a US distributor and resell on the SAME listing
(like the mason-jar lids he sold before). Expect few hits; track every one.

Find, on the Amazon/Keepa tabs (no new tabs):
- Branded listings, ≥300 units/mo, Buy Box $15–80, 3–15 FBA sellers (several resellers = brand allows resale).
- Amazon holds the Buy Box ≤30% (Keepa "Amazon" Buy Box share), price swing ≤15% over 90 days.
- No food, drink or clothing; halal; no hazmat. Skip brands known to sell direct-only, enforce MAP hard,
  or file IP complaints (look for reviews/seller forums mentioning takedowns; listings where resellers vanish).
- Good hunting: housewares, canning/kitchen tools, hardware, office, pet, garden, auto care, craft supplies —
  mid-size US brands with distributor networks.
Report JSON: `"track": "wholesale"`, `brand`, `listing{asin,url,buybox_avg90,fba_fee,monthly_units,fba_sellers,
amazon_buybox_share,price_swing_90d}`, `access{brand,category,checked_on}`, `supplier{name,url,unit_price,notes}`, `why`.
