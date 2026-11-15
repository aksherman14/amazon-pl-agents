"""Go / no-go evaluation. A product moves forward only if every hard gate passes."""
from __future__ import annotations
from . import config as C
from .calc import landed_cost, unit_economics, first_order, cash_needed
from .stability import check as stability_check, check_summary


def is_trader(m: dict) -> bool:
    name = (m.get("name") or "").lower()
    return (m.get("type", "").lower() != "manufacturer"
            or any(w in name for w in C.TRADER_NAME_WORDS))


def evaluate(p: dict) -> dict:
    fails, warns = [], []
    amz = p.get("amazon", {})
    tops = amz.get("top_listings", [])
    costs = p.get("costs", {})

    # --- Restrictions (Seller Central) ---
    r = p.get("restrictions", {})
    if r.get("can_list") is False:
        fails.append(f"Restricted on your account: {r.get('note', 'approval required')}")
    elif r.get("can_list") is not True:
        warns.append("Sellability NOT checked yet (Seller Central inactive) — verify before ordering")

    # --- Compliance ---
    comp = p.get("compliance", {})
    if comp.get("halal_ok") is not True:
        fails.append("Halal/lawful check not passed")
    if comp.get("hazmat"):
        fails.append("Hazmat / dangerous goods")
    if str(comp.get("patent_risk", "")).lower() not in ("none found", "low"):
        fails.append(f"Patent risk: {comp.get('patent_risk', 'not checked')}")

    # --- Market ---
    sell = costs.get("sell_price") or 0
    if not (C.PRICE_MIN <= sell <= C.PRICE_MAX):
        fails.append(f"Sell price ${sell} outside ${C.PRICE_MIN:.0f}–{C.PRICE_MAX:.0f}")
    if amz.get("amazon_sells", False) and not C.AMAZON_SELLS:
        fails.append("Amazon sells this itself")
    easy = sum(1 for t in tops if (t.get("reviews") or 0) < C.TOP_SELLER_MAX_REVIEWS)
    if easy < C.MIN_EASY_COMPETITORS:
        fails.append(f"Only {easy} of top listings under {C.TOP_SELLER_MAX_REVIEWS} reviews")
    units = sum(t.get("monthly_units") or 0 for t in tops)
    if units < C.MIN_NICHE_MONTHLY_UNITS:
        fails.append(f"Niche demand {units}/mo below {C.MIN_NICHE_MONTHLY_UNITS}")
    brand_units: dict[str, int] = {}
    for t in tops:
        brand_units[t.get("brand", "?")] = brand_units.get(t.get("brand", "?"), 0) + (t.get("monthly_units") or 0)
    top_brand, top_share = None, 0.0
    if units:
        top_brand, bu = max(brand_units.items(), key=lambda kv: kv[1])
        top_share = bu / units
        if top_share > C.MAX_BRAND_SHARE:
            fails.append(f"{top_brand} holds {top_share:.0%} of niche sales")
    if any(t.get("is_private_label") is False for t in tops[:3]):
        warns.append("A large/established brand is in the top 3")

    # --- Stability ---
    h = p.get("history", {})
    if h.get("price"):
        stab = stability_check(h["price"], h.get("bsr"), h.get("sellers"), h.get("monthly_units"))
    else:  # Keepa free tier: per-competitor price stats
        stab = {"metrics": {}, "flags": [], "stable": True}
        for t in tops:
            if t.get("keepa"):
                s = check_summary(t["keepa"])
                stab["flags"] += [f"{t.get('brand')}: {f}" for f in s["flags"]]
                if t is tops[0] or not stab["metrics"]:
                    stab["metrics"] = s["metrics"]
        if not any(t.get("keepa") for t in tops):
            stab["flags"].append("No Keepa price data")
    if not h.get("bsr"):
        warns.append("Sales-rank spike check not done (needs Keepa Pro)")
    if not h.get("sellers"):
        warns.append("Seller-count trend not checked (needs Keepa Pro)")
    for f in stab["flags"]:
        (warns if f.startswith("Seasonal") else fails).append(f)
    # size and price on the 12-month median, not today's price
    price_basis = stab["metrics"].get("price_median_365d") or sell
    proof = costs.get("price_proof_asin")
    if proof:
        pl = next((t for t in tops if t.get("asin") == proof), None)
        k = (pl or {}).get("keepa") or {}
        if pl and k.get("avg180") and (pl.get("monthly_units") or 0) >= 300:
            price_basis = k["avg180"]
            warns.append(f"Priced as premium: proof listing {pl.get('brand')} holds ${k['avg180']:.2f} (180-day avg) at ~{pl['monthly_units']}/mo")
        else:
            fails.append("Premium price proof listing missing Keepa history or sales")
    use_price = min(sell, price_basis) if price_basis else sell

    # --- Complaints ---
    fixable = [c for c in p.get("complaints", []) if c.get("fixable") and not c.get("competitor_fixed")]
    if not fixable:
        fails.append("No fixable complaint left unsolved by competitors — no improvement angle")

    # --- Sourcing ---
    mfrs = [m for m in p.get("manufacturers", []) if not is_trader(m)
            and (m.get("years") or 0) >= C.MIN_SUPPLIER_YEARS]
    traders = [m.get("name") for m in p.get("manufacturers", []) if is_trader(m)]
    if traders:
        warns.append(f"Dropped as traders: {', '.join(traders)}")
    if len(mfrs) < C.MIN_MANUFACTURERS:
        fails.append(f"Only {len(mfrs)} verified manufacturer(s); need {C.MIN_MANUFACTURERS}")

    # --- Economics (on best verified factory) ---
    econ = order = cash = None
    if mfrs and costs.get("fba_fee"):
        best = min(mfrs, key=lambda m: m.get("unit_price") or 1e9)
        landed = landed_cost(best["unit_price"], costs.get("freight_per_unit", 0),
                             costs.get("duty_rate", 0), costs.get("packaging_per_unit", 0))
        bundle_items = (p.get("bundle") or {}).get("items", [])
        landed = round(landed + sum(i.get("unit_cost") or 0 for i in bundle_items if (p.get("bundle") or {}).get("included", True)), 2)
        econ = unit_economics(use_price, landed, costs["fba_fee"],
                              costs.get("referral_fee", C.REFERRAL_FEE))
        econ["factory"] = best.get("name")
        econ["price_basis"] = "premium, proven by competitor 180-day avg" if proof else ("market median" if use_price != sell else "current")
        if econ["net_margin"] < C.MIN_NET_MARGIN:
            fails.append(f"Net margin {econ['net_margin']:.0%} < {C.MIN_NET_MARGIN:.0%}")
        if econ["roi"] < C.MIN_ROI:
            fails.append(f"ROI {econ['roi']:.0%} < {C.MIN_ROI:.0%}")
        order = first_order(p.get("mid_competitor_daily_units") or 0, best.get("moq"))
        if order["note"]:
            warns.append(order["note"])
        cash = cash_needed(order["units"], landed, sell_price=use_price)
    else:
        fails.append("Economics incomplete (need factory price + FBA fee from Revenue Calculator)")

    return {
        "verdict": "GO" if not fails else "NO-GO",
        "fails": fails, "warnings": warns,
        "niche_monthly_units": units, "top_brand": top_brand, "top_brand_share": round(top_share, 2),
        "stability": stab, "economics": econ, "first_order": order, "cash": cash,
        "manufacturers_ok": mfrs, "fixable_complaints": fixable,
    }
