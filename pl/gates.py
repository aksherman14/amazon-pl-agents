"""Go / no-go evaluation. A product moves forward only if every hard gate passes."""
from __future__ import annotations
from . import config as C
from .calc import landed_cost, unit_economics, first_order, cash_needed
from .stability import check as stability_check, check_summary
from . import analysis as A


def is_trader(m: dict) -> bool:
    name = (m.get("name") or "").lower()
    t = m.get("type", "").lower()
    return ("manufacturer" not in t or any(w in t for w in ("trading", "multispecialty", "check"))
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
    amazon_retail = amz.get("amazon_retail", amz.get("amazon_sells"))
    if amazon_retail and not C.AMAZON_SELLS:
        fails.append("Amazon Retail sells this itself")
    easy = sum(1 for t in tops if (t.get("reviews") or 0) < C.TOP_SELLER_MAX_REVIEWS)
    if easy < C.MIN_EASY_COMPETITORS:
        fails.append(f"Only {easy} of top listings under {C.TOP_SELLER_MAX_REVIEWS} reviews")
    # Niche units: unique parent listings only (variations counted once). Estimates (badges).
    seen, uniq = set(), []
    for t in tops:
        key = t.get("parent_asin") or t.get("asin")
        if key in seen:
            continue
        seen.add(key)
        uniq.append(t)
    tops_u = uniq
    units = sum(t.get("monthly_units") or 0 for t in tops_u)
    # Demand tiers (Ali 2026-11-15): per competing listing, last 30 days, estimates.
    comp_l = [t for t in tops_u if t.get("comparable", True)]
    brands_main = sorted({t.get("brand", "?") for t in comp_l if (t.get("monthly_units") or 0) >= C.MAIN_MIN_UNITS})
    brands_watch = sorted({t.get("brand", "?") for t in comp_l if (t.get("monthly_units") or 0) >= C.WATCH_MIN_UNITS})
    if len(brands_main) >= C.MIN_BRANDS_AT_THRESHOLD:
        tier = "main"
    elif len(brands_watch) >= C.MIN_BRANDS_AT_THRESHOLD:
        tier = "secondary"
    else:
        tier = None
        fails.append(f"Demand: only {len(brands_watch)} competing brand(s) at {C.WATCH_MIN_UNITS}+/mo "
                     f"({len(brands_main)} at {C.MAIN_MIN_UNITS}+) — need {C.MIN_BRANDS_AT_THRESHOLD}")
    brand_units: dict[str, int] = {}
    for t in tops_u:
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
        stab = {"metrics": {}, "flags": [], "stable": True, "other_flags": []}
        proof_asin = costs.get("price_proof_asin") if costs.get("price_basis") == "proven_listing" else None
        for t in tops:
            if t.get("keepa"):
                s = check_summary(t["keepa"])
                # Ali 2026-11-16: only the listing our price is based on can fail the product;
                # other competitors' price moves are warnings.
                if proof_asin and t.get("asin") != proof_asin:
                    stab["other_flags"] += [f"{t.get('brand')}: {f}" for f in s["flags"]]
                else:
                    stab["flags"] += [f"{t.get('brand')}: {f}" for f in s["flags"]]
                if t is tops[0] or not stab["metrics"]:
                    stab["metrics"] = s["metrics"]
        if not any(t.get("keepa") for t in tops):
            stab["flags"].append("No Keepa price data")
    if not h.get("bsr") and not h.get("bsr_summary"):
        warns.append("Sales-rank spike check not done")
    if not h.get("sellers") and h.get("new_listings_share") is None:
        warns.append("New-competitor trend not checked")
    if (h.get("new_listings_share") or 0) > C.MAX_SELLER_GROWTH_90D:
        fails.append(f"{h['new_listings_share']:.0%} of top listings launched in last 6 months — crowding fast")
    for f in stab["flags"]:
        (warns if f.startswith("Seasonal") else fails).append(f)
    warns += [f"Competitor price move (not our price basis): {f}" for f in stab.get("other_flags", [])]
    # Price basis = LOWEST price among comparable sellers doing >=300/mo (Ali's rule),
    # and never above their 180-day averages.
    comps = [t for t in tops if t.get("comparable", True) and (t.get("monthly_units") or 0) >= 300 and t.get("price")]
    lows = [t["price"] for t in comps] + [((t.get("keepa") or {}).get("avg180")) for t in comps if (t.get("keepa") or {}).get("avg180")]
    lowest = min([sell] + [x for x in lows if x]) if lows else sell
    use_price = lowest
    basis_label = "lowest comparable seller price"
    proof = None
    if costs.get("price_basis") == "proven_listing":
        # Reference-reel method: judge at the price a proven best-seller actually holds
        # (its 90-day Keepa average, never above today's price). Lowest comparable shown alongside.
        pa = costs.get("price_proof_asin")
        proof = next((t for t in tops if t.get("asin") == pa), None)
        if not proof:
            fails.append("price_basis=proven_listing but price_proof_asin not in top_listings")
        else:
            kp = proof.get("keepa") or {}
            use_price = min(x for x in [proof.get("price"), kp.get("avg90")] if x)
            basis_label = f"proven listing {pa} ({proof.get('monthly_units')}/mo) 90-day avg"

    # --- Complaints ---
    fixable = [c for c in p.get("complaints", []) if c.get("fixable") and not c.get("competitor_fixed")
               and c.get("type", "defect") not in ("shipping", "isolated")]
    if not fixable:
        fails.append("No fixable complaint left unsolved by competitors — no improvement angle")

    # --- Weight (Ali 2026-11-21: nothing over 2 lb) ---
    wg = p.get("weight_g")
    if wg is None:
        warns.append("Product weight not recorded — must be ≤ 2 lb")
    elif wg > C.MAX_PRODUCT_WEIGHT_G:
        fails.append(f"Weight {wg / 453.6:.1f} lb > 2 lb — sourcing/shipping too expensive")

    # --- Sourcing ---
    mfrs = [m for m in p.get("manufacturers", []) if not is_trader(m)
            and (m.get("years") or 0) >= C.MIN_SUPPLIER_YEARS]
    traders = [m.get("name") for m in p.get("manufacturers", []) if is_trader(m)]
    if traders:
        warns.append(f"Dropped as traders: {', '.join(traders)}")
    if len(mfrs) < C.MIN_MANUFACTURERS:
        fails.append(f"Only {len(mfrs)} verified manufacturer(s); need {C.MIN_MANUFACTURERS}")

    # --- Economics (on best verified factory) ---
    econ = order = cash = best = None
    if mfrs and costs.get("fba_fee"):
        best = min(mfrs, key=lambda m: (m.get("country", "CN") != "CN", m.get("unit_price") or 1e9))  # China first
        duty = C.DUTY_BY_COUNTRY.get(best.get("country", "CN"), C.DEFAULT_DUTY) if costs.get("duty_rate") is None else costs["duty_rate"]
        landed = landed_cost(best["unit_price"], costs.get("freight_per_unit", 0),
                             duty, costs.get("packaging_per_unit", 0))
        bundle_items = (p.get("bundle") or {}).get("items", [])
        landed = round(landed + sum(i.get("unit_cost") or 0 for i in bundle_items if (p.get("bundle") or {}).get("included", True)), 2)
        cuft = costs.get("package_cuft") or C.DEFAULT_CUFT
        months_held = 2  # avg inventory age at FBA for a 60-day order
        storage = round(cuft * C.STORAGE_PER_CUFT_MONTH * months_held, 2)
        inbound = costs.get("inbound_placement", C.INBOUND_PLACEMENT)
        econ = unit_economics(use_price, landed, costs["fba_fee"],
                              costs.get("referral_fee", C.REFERRAL_FEE),
                              storage_per_unit=storage, inbound_per_unit=inbound)
        econ["factory"] = best.get("name")
        econ["price_basis"] = basis_label
        if use_price != lowest:
            low_e = unit_economics(lowest, landed, costs["fba_fee"], costs.get("referral_fee", C.REFERRAL_FEE),
                                   storage_per_unit=storage, inbound_per_unit=inbound)
            econ["at_lowest"] = {"price": lowest, "net_profit": low_e["net_profit"], "net_margin": low_e["net_margin"]}
            warns.append(f"If forced to the cheapest comparable price ${lowest:.2f}: net ${low_e['net_profit']:.2f} ({low_e['net_margin']:.0%})")
        if econ["net_margin"] < C.MIN_NET_MARGIN:
            fails.append(f"Net margin {econ['net_margin']:.0%} < {C.MIN_NET_MARGIN:.0%}")
        if econ["roi"] < C.MIN_ROI:
            fails.append(f"ROI {econ['roi']:.0%} < {C.MIN_ROI:.0%}")
        order = first_order(p.get("mid_competitor_daily_units") or 0, best.get("moq"))
        if order["note"]:
            warns.append(order["note"])
        monthly = (p.get("mid_competitor_daily_units") or 0) * 30
        extra_launch_ads = round(monthly * C.LAUNCH_MONTHS * use_price * (C.LAUNCH_TACOS - C.TACOS), 2)
        cash = cash_needed(order["units"], landed, samples=C.SAMPLES_COST, sell_price=use_price,
                           launch_ads=extra_launch_ads)
        cash["inspection"] = C.INSPECTION_COST
        cash["total"] = round(cash["total"] + C.INSPECTION_COST, 2)
        econ["launch_ads_extra"] = extra_launch_ads
        econ["net_at_launch_ads"] = round(econ["net_profit"] - use_price * (C.LAUNCH_TACOS - C.TACOS), 2)
    else:
        fails.append("Economics incomplete (need factory price + FBA fee from Revenue Calculator)")

    ev = {
        "gates_pass": not fails,
        "fails": fails, "warnings": warns,
        "niche_monthly_units": units, "top_brand": top_brand, "top_brand_share": round(top_share, 2),
        "stability": stab, "economics": econ, "first_order": order, "cash": cash,
        "manufacturers_ok": mfrs, "fixable_complaints": fixable,
        "lowest_comparable": lowest, "tier": tier, "brands_main": brands_main, "brands_watch": brands_watch,
        "amazon_retail": amazon_retail,
    }
    ev["scenarios"] = None
    if econ:
        econ["profit_before_ads"] = round(econ["net_profit"] + econ["ads"], 2)
        econ["formulas"] = ("net = price − landed − FBA − referral − inbound − storage − ads − returns; "
                            "margin = net ÷ price; ROI = net ÷ landed")
        ev["scenarios"] = A.our_sales(econ, order, p, best)

    nc = A.newcomers(p, units)
    ad = A.ads(econ, costs) if econ else None
    st = A.stress(econ, econ["landed_cost"], costs, order, p.get("mid_competitor_daily_units") or 0) if econ else None
    evid = A.evidence(p, ev, nc, ad)
    ev.update(newcomers=nc, ads=ad, stress=st, evidence=evid, **A.final(ev, nc, st, evid))
    ev["unverified"] = [e["label"] for e in evid if e["status"] != A.VERIFIED]
    ev["confidence"] = A.confidence(evid)
    return ev
