"""Agents 15–17 (food allowed — halal-checked; drinks and clothing excluded): wholesale / brand-resale track.
15 Brand scout  — finds branded listings already shared by several resellers (proof the brand allows resale).
16 Brand access — can Ali list this brand/category without approval? (Seller Central "Add a product"; until
                  the account is active this stays unknown.)
17 Wholesale profit — max price Ali can pay the distributor and still hit 15% margin / 30% ROI.
Verdict: CONTACT SUPPLIER / WATCH / REJECT."""
from __future__ import annotations
from . import config as C


def max_buy_price(price: float, fba: float, referral: float = C.REFERRAL_FEE) -> dict:
    after_fees = price - fba - price * referral - price * C.WS_RETURNS - C.WS_PREP_INBOUND - C.WS_FREIGHT_US
    by_roi = after_fees / (1 + C.WS_MIN_ROI)
    by_margin = after_fees - C.WS_MIN_MARGIN * price
    return {"after_fees": round(after_fees, 2), "max_buy": round(max(0.0, min(by_roi, by_margin)), 2),
            "pct_of_price": round(max(0.0, min(by_roi, by_margin)) / price, 2) if price else 0}


def evaluate_wholesale(p: dict) -> dict:
    fails, watch, notes = [], [], []
    L = p.get("listing", {})
    cat = (p.get("category") or "").lower()
    if any(w in cat for w in C.WS_EXCLUDE_CATEGORIES):
        fails.append("Excluded category (drinks/clothing)")
    comp = p.get("compliance") or {}
    if comp.get("halal_ok") is False:
        fails.append("Not halal")
    is_food = p.get("is_food") or any(w in cat for w in C.WS_FOOD_WORDS)
    if is_food:
        text = f"{p.get('name', '')} {comp.get('ingredients', '')}".lower()
        bad = [w for w in C.WS_HARAM_WORDS if w in text]
        if bad:
            fails.append(f"Haram/doubtful ingredient: {', '.join(bad)}")
        if comp.get("halal_ok") is not True:
            watch.append("Halal not confirmed — check ingredients / halal certificate")
        if comp.get("shelf_life_days") is None:
            watch.append("Shelf life unknown (FBA needs 90+ days left on arrival)")
        elif comp["shelf_life_days"] < C.WS_FOOD_MIN_SHELF_DAYS:
            fails.append(f"Shelf life {comp['shelf_life_days']} days < 90 needed for FBA")
        if comp.get("meltable"):
            notes.append("Meltable: FBA accepts it only Oct 16 – Apr 14")
        notes.append("Grocery usually needs category approval — distributor invoice + expiry-dated stock")
    sellers = L.get("fba_sellers")
    units = L.get("monthly_units") or 0
    if sellers is None:
        watch.append("FBA seller count unknown")
    elif sellers < C.WS_MIN_FBA_SELLERS:
        fails.append(f"Only {sellers} FBA seller(s) — brand may not allow resellers")
    elif sellers > C.WS_MAX_FBA_SELLERS:
        fails.append(f"{sellers} FBA sellers — Buy Box split too thin")
    if units < C.WS_MIN_MONTHLY_UNITS:
        fails.append(f"Listing sells {units}/mo, need {C.WS_MIN_MONTHLY_UNITS}")
    per_seller = round(units / sellers) if sellers else None
    if per_seller is not None and per_seller < C.WS_MIN_UNITS_PER_SELLER:
        fails.append(f"Only ~{per_seller} units/mo per seller")
    amz = L.get("amazon_buybox_share")
    if amz is None:
        watch.append("Amazon Buy Box share unknown")
    elif amz > C.WS_MAX_AMAZON_BUYBOX:
        fails.append(f"Amazon wins the Buy Box {amz:.0%} of the time")
    swing = L.get("price_swing_90d")
    if swing is None:
        watch.append("Price history not checked")
    elif swing > C.WS_MAX_PRICE_SWING:
        fails.append(f"Price swings {swing:.0%} in 90 days — race to the bottom")
    acc = p.get("access", {})  # {"brand": "ungated"|"approval"|"restricted"|None, "category": ..., "checked_on": ...}
    if acc.get("brand") in ("restricted",) or acc.get("category") in ("restricted",):
        fails.append("Brand/category restricted on your account")
    elif acc.get("brand") == "approval" or acc.get("category") == "approval":
        watch.append("Needs approval (invoice from an authorised distributor usually unlocks it)")
    elif acc.get("brand") != "ungated":
        watch.append("Brand access not checked yet (Seller Central)")
    lk = acc.get("approval_likelihood")
    if acc.get("brand") != "ungated" and lk in ("high", "medium"):
        watch[:] = [w for w in watch if not w.startswith("Brand access not checked")]
        notes.append(f"Approval likelihood {lk}: " + (acc.get("requirements") or "invoice from authorised distributor"))
    elif lk == "low":
        fails.append("Approval unlikely (brand-direct only / brand-approved sellers)")
    if L.get("ip_complaints"):
        fails.append("Brand files IP complaints against resellers")
    if L.get("brand_sells_direct_only"):
        fails.append("Brand sells only direct / MAP-enforced, no distributors")

    price, fba = L.get("buybox_avg90") or L.get("price") or 0, L.get("fba_fee")
    ref = 0.08 if is_food and price <= 15 else C.REFERRAL_FEE  # grocery: 8% at $15 or less
    mb = max_buy_price(price, fba, ref) if price and fba else None
    econ = None
    buy = (p.get("supplier") or {}).get("unit_price") or min(
        [x["unit_price"] for x in p.get("suppliers", []) if x.get("unit_price")], default=None)
    if mb and buy:
        net = round(mb["after_fees"] - buy, 2)
        econ = {"buy": buy, "net": net, "margin": round(net / price, 3), "roi": round(net / buy, 3)}
        if econ["margin"] < C.WS_MIN_MARGIN or econ["roi"] < C.WS_MIN_ROI:
            fails.append(f"At ${buy:.2f} cost: {econ['margin']:.0%} margin / {econ['roi']:.0%} ROI")
    elif not mb:
        watch.append("FBA fee or Buy Box price missing")
    if not ((p.get("supplier") or {}).get("name") or p.get("suppliers")):
        notes.append("Distributor not found yet — check brand's 'wholesale / become a retailer' page")
    verdict = C.V_REJECT if fails else (C.V_WATCH if watch else C.V_CONTACT)
    return {"verdict": verdict, "is_food": bool(is_food), "likelihood": lk or ("open" if acc.get("brand") == "ungated" else "unknown"), "fails": fails, "watch": watch, "notes": notes,
            "per_seller": per_seller, "max_buy": mb, "econ": econ}


def worth_sending(ev: dict, p: dict) -> tuple[bool, str]:
    """Only leads Ali can act on reach the wholesale channel (Ali, 2026-11-15: no wasted-time outputs).
    Send: CONTACT SUPPLIER; or WATCH whose ONLY open item is the Seller Central check, with approval
    likelihood open/high, an authorised source found and room to buy (max buy price > 0)."""
    if ev["verdict"] == C.V_REJECT:
        return False, ev["fails"][0]
    mb = (ev.get("max_buy") or {}).get("max_buy") or 0
    has_source = any(x.get("authorised") is True for x in (p.get("suppliers") or [])) or bool((p.get("supplier") or {}).get("name"))
    if mb <= 0:
        return False, "no room to buy at a profit"
    if ev.get("likelihood") not in ("open", "high"):
        return False, f"approval likelihood {ev.get('likelihood')}"
    if ev["verdict"] == C.V_CONTACT:
        return (True, "") if has_source else (False, "no authorised source found yet")
    only_access = all(w.startswith(("Brand access not checked", "Needs approval")) for w in ev["watch"])
    if only_access and ev.get("likelihood") in ("open", "high") and has_source:
        return True, ""
    return False, "; ".join(ev["watch"]) or "not actionable yet"
