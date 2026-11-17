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

## Food (Ali, 2026-11-15)
Food IS allowed on the wholesale track (big opportunity); drinks are NOT (heavy), clothing NOT.
- Halal: no pork/gelatin/alcohol/lard/vanilla extract etc. Set `compliance.halal_ok` (ingredients checked or
  halal certificate) and `compliance.ingredients`. Unconfirmed → WATCH.
- `compliance.shelf_life_days` (FBA needs ≥90 days left on arrival); `compliance.meltable` (FBA Oct 16–Apr 14 only).
- Grocery is usually gated: approval needs a distributor invoice; note it, don't reject.
- Good targets: honey, dates, spices, nuts/dried fruit, baking mixes, sauces, tea leaves, halal snacks — shelf-stable, light.
- Telegram: food leads come as "🍯 WHOLESALE FOOD LEAD", other leads "🏪 WHOLESALE LEAD", each framed by bars,
  plus their own "🏪 Wholesale scan" summary message, separate from the private-label summary.

## Delivery (Ali, 2026-11-15)
Existing-brand leads go ONLY to their own bot + chat (secrets TELEGRAM_EX_BRANDS_BOT_TOKEN, TELEGRAM_EX_BRANDS_CHAT_ID). Held in research/wholesale-held.md until the seller account is live (pl/config.py SELLER_ACCOUNT_ACTIVE = True). Never mixed into the main chat.
Only actionable leads are sent (pl/wholesale.worth_sending): CONTACT SUPPLIER with a source, or WATCH where the only
open item is the Seller Central check AND approval likelihood is open/high AND an authorised source is found.
Everything else → research/wholesale-held.md (not sent). No reject lists in the channel.
