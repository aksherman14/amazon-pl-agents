"""Agents 8–10 + 14: new-seller opportunity, ad economics, stress test, evidence quality,
and the final Reject / Watch / Request samples verdict."""
from __future__ import annotations
from datetime import date
from . import config as C
from .calc import unit_economics

VERIFIED, ESTIMATED, UNKNOWN = "verified", "estimated", "unknown"


def _months_since(ym: str, today: date) -> int | None:
    try:
        y, m = (int(x) for x in str(ym)[:7].split("-"))
        return (today.year - y) * 12 + today.month - m
    except Exception:
        return None


# ---------- 8. New-seller opportunity ----------
def newcomers(p: dict, niche_units: int, today: date | None = None) -> dict:
    today = today or date.today()
    tops = p.get("amazon", {}).get("top_listings", [])
    dated = [t for t in tops if t.get("listed_since")]
    if len(dated) < 3:
        share = (p.get("history") or {}).get("new_listings_share")
        return {"status": UNKNOWN, "winning": [], "share": None,
                "text": "Launch dates not collected — can't tell if new brands get sales"
                        + (f" (rough: {share:.0%} of top listings are recent)" if share is not None else "")}
    new = [t for t in dated if (_months_since(t["listed_since"], today) or 99) <= C.NEWCOMER_MONTHS]
    winning = [t for t in new if (t.get("monthly_units") or 0) >= C.NEWCOMER_MIN_UNITS]
    units = sum(t.get("monthly_units") or 0 for t in new)
    comp_units = sum(t.get("monthly_units") or 0 for t in tops if t.get("comparable", True)) or niche_units
    share = units / comp_units if comp_units else 0
    ok = len(winning) >= C.MIN_WINNING_NEWCOMERS
    names = ", ".join(f"{t.get('brand')} ({t.get('listed_since')}, {t.get('monthly_units')}/mo)" for t in winning[:4])
    return {"status": ESTIMATED, "ok": ok, "winning": winning, "share": round(share, 2),
            "text": (f"{len(winning)} listings under {C.NEWCOMER_MONTHS} months old sell "
                     f"{C.NEWCOMER_MIN_UNITS}+/mo, newcomers take {share:.0%} of same-style sales"
                     + (f": {names}" if names else "")
                     if ok else f"Only {len(winning)} newcomer(s) under {C.NEWCOMER_MONTHS} months sell "
                                f"{C.NEWCOMER_MIN_UNITS}+/mo — demand stays with established listings")}


# ---------- 9. Advertising economics ----------
def ads(econ: dict, costs: dict) -> dict:
    price = econ["sell_price"]
    pre_ad = round(econ["net_profit"] + econ["ads"], 2)       # profit before any ad spend
    out = {"profit_before_ads": pre_ad, "breakeven_cost_per_order": pre_ad,
           "breakeven_acos": round(pre_ad / price, 2) if price else 0}
    cpc, cvr = costs.get("cpc"), costs.get("cvr")
    if cpc and cvr:
        cpo = round(cpc / cvr, 2)
        out.update(cost_per_order=cpo, status=costs.get("cpc_status", ESTIMATED),
                   profit_on_ad_order=round(pre_ad - cpo, 2),
                   text=f"CPC ${cpc:.2f} ÷ {cvr:.0%} conversion = ${cpo:.2f} per ad order")
    else:
        out.update(cost_per_order=None, status=UNKNOWN, profit_on_ad_order=None,
                   text=f"Real CPC unknown (needs Ads console). Margin uses {C.TACOS:.0%} of sales as ad budget")
    out["max_cpc_at_10pct"] = round(pre_ad * 0.10, 2)
    return out


# ---------- 10. Stress test ----------
def stress(econ: dict, landed: float, costs: dict, order: dict | None, daily: float) -> dict:
    fba, ref = econ["fba_fee"], costs.get("referral_fee", C.REFERRAL_FEE)
    extra = econ.get("storage", 0) + econ.get("inbound", 0)
    price = econ["sell_price"]
    lo_p = price * (1 - C.STRESS_PRICE_DROP)
    hi_c = landed * (1 + C.STRESS_COST_RISE)

    def m(pr, lc, st=0.0):
        e = unit_economics(pr, lc, fba, ref, storage_per_unit=econ.get("storage", 0) + st,
                           inbound_per_unit=econ.get("inbound", 0))
        return {"net": e["net_profit"], "margin": e["net_margin"]}

    months = round(order["units"] / (daily * 30), 1) if order and daily else None
    slow_months = round(months / C.STRESS_SALES_FACTOR, 1) if months else None
    slow_extra_storage = econ.get("storage", 0)  # storage roughly doubles when it sits twice as long
    rows = {
        "price": {"label": f"Price −{C.STRESS_PRICE_DROP:.0%} (${lo_p:.2f})", **m(lo_p, landed)},
        "cost": {"label": f"Landed cost +{C.STRESS_COST_RISE:.0%} (${hi_c:.2f})", **m(price, hi_c)},
        "slow": {"label": f"Sales at {C.STRESS_SALES_FACTOR:.0%} speed"
                          + (f" (first order lasts {slow_months} mo, not {months})" if months else ""),
                 **m(price, landed, slow_extra_storage)},
        "all": {"label": "All three together", **m(lo_p, hi_c, slow_extra_storage)},
    }
    worst_single = min(rows[k]["margin"] for k in ("price", "cost", "slow"))
    return {"rows": rows, "months_to_sell": months, "slow_months": slow_months,
            "worst_single": worst_single, "weak": worst_single < C.STRESS_MIN_MARGIN_SINGLE}


# ---------- 14. Evidence quality ----------
def evidence(p: dict, ev: dict, nc: dict, ad: dict | None) -> list[dict]:
    """Every important number: what it is, source, date, status. p['evidence'][key] overrides."""
    costs, tops = p.get("costs", {}), p.get("amazon", {}).get("top_listings", [])
    proof = next((t for t in tops if t.get("asin") == costs.get("price_proof_asin")), None)
    checked = p.get("checked_on") or p.get("date") or ""
    mf = (ev.get("manufacturers_ok") or [{}])[0]
    rows = [
        ("price", "Sell price", "Keepa 90-day avg" if (proof or {}).get("keepa") else "Amazon listing today",
         VERIFIED if (proof or {}).get("keepa") else ESTIMATED),
        ("demand", "Niche demand", "Amazon 'bought in past month' badges", ESTIMATED),
        ("brand_share", "Top brand share", "from the same badges", ESTIMATED),
        ("newcomers", "New-seller traction", "listing launch dates (Keepa)", nc["status"]),
        ("stability", "Price/rank stability", "Keepa history" if any(t.get("keepa") for t in tops) or (p.get("history") or {}).get("bsr_summary") else "none",
         VERIFIED if any(t.get("keepa") for t in tops) or (p.get("history") or {}).get("price") else UNKNOWN),
        ("fba_fee", "FBA fee", costs.get("fba_fee_source", "Keepa Pick&Pack / estimate"),
         VERIFIED if costs.get("fba_fee_source") in ("revenue_calculator", "seller_central") else ESTIMATED),
        ("factory_price", "Factory price", "Alibaba listing price, not a quote", ESTIMATED),
        ("duty", "Import duty", "rule of thumb 40% China / 20% other — confirm HTS code", ESTIMATED),
        ("freight", "Freight", "~$1.50/kg sea+trucking estimate", ESTIMATED),
        ("ads", "Ad cost per order", "Ads console" if ad and ad["status"] != UNKNOWN else "not available yet",
         ad["status"] if ad else UNKNOWN),
        ("returns", "Return rate", "Product Opportunity Explorer (needs seller account)", UNKNOWN),
        ("sellable", "Allowed to sell", "Seller Central",
         VERIFIED if (p.get("restrictions") or {}).get("can_list") is True else UNKNOWN),
        ("compliance", "Claims / FDA / IP", "desk check: claims wording, FDA class, USPTO trademark + design-patent search",
         ESTIMATED if all(k in (p.get("compliance") or {}) for k in ("claims_check", "fda_class", "ip_check")) else UNKNOWN),
        ("capability", "Factory can make the improved version", f"listing only ({mf.get('name', '?')})",
         VERIFIED if mf.get("capability_verified") else UNKNOWN),
        ("units_scope", "Sales scope (parent / child / ASIN)", "recorded per listing",
         ESTIMATED if tops and all(t.get("units_scope") for t in tops) else UNKNOWN),
        ("differentiation", "Why customers would pick ours", "complaint analysis", ESTIMATED if p.get("differentiation") else UNKNOWN),
        ("costs_quoted", "Material costs quoted", "supplier quotes",
         VERIFIED if mf.get("price_type") == "quoted" else ESTIMATED),
    ]
    period = {"demand": "last 30 days", "brand_share": "last 30 days", "price": "90 days", "stability": "90–365 days"}
    over = p.get("evidence", {})
    out = []
    for key, label, src, st in rows:
        o = over.get(key, {})
        out.append({"key": key, "label": label, "source": o.get("source", src), "date": o.get("date", checked),
                    "period": o.get("period", period.get(key, "")), "status": o.get("status", st)})
    return out


# ---------- Our sales scenarios + reorder (ASSUMPTIONS, not forecasts) ----------
def our_sales(econ: dict, order: dict | None, p: dict, best: dict | None) -> dict:
    from statistics import median
    tops = [t for t in p.get("amazon", {}).get("top_listings", []) if t.get("comparable", True)
            and (t.get("monthly_units") or 0) >= C.WATCH_MIN_UNITS]
    comp_daily = p.get("mid_competitor_daily_units") or (median(t["monthly_units"] for t in tops) / 30 if tops else 0)
    rows = {}
    for k, share in C.OUR_SALES_SCENARIOS.items():
        d = comp_daily * share
        rows[k] = {"share": share, "daily": round(d, 1), "monthly_units": round(d * 30),
                   "monthly_profit": round(d * 30 * econ["net_profit"], 0)}
    out = {"competitor_daily": round(comp_daily, 1), "rows": rows,
           "note": "Assumptions as a share of a typical qualifying competitor — not a forecast"}
    if order and rows["base"]["daily"]:
        lead = ((best or {}).get("lead_days") or C.PRODUCTION_DAYS) + C.SHIPPING_DAYS + C.REORDER_SAFETY_DAYS
        last = order["units"] / rows["base"]["daily"]
        out["reorder"] = {"lead_days": lead, "stock_lasts_days": round(last),
                          "reorder_on_day": max(0, round(last - lead)),
                          "cash": round(order["units"] * econ["landed_cost"], 0),
                          "note": ("reorder must be placed before stock arrives at FBA — order 2 overlaps order 1"
                                   if last < lead else "")}
    return out


# Unknowns we accept for now (can't be known before the seller account / samples exist).
EXPECTED_UNKNOWN = {"ads", "returns", "sellable", "capability"}


def confidence(evid: list[dict]) -> str:
    v = sum(e["status"] == VERIFIED for e in evid)
    u = sum(e["status"] == UNKNOWN for e in evid)
    return "high" if v >= len(evid) / 2 and u <= 2 else "low" if u > 5 else "medium"


def final(ev: dict, nc: dict, st: dict | None, evid: list[dict]) -> dict:
    if ev["fails"]:
        return {"verdict": C.V_REJECT, "reason": ev["fails"][0]}
    econ = ev.get("economics") or {}
    if ev.get("tier") == "secondary":  # 500–999/mo: watchlist only, and only if attractive
        attractive = (econ.get("net_margin", 0) >= C.WATCH_TIER_MIN_MARGIN and nc.get("ok")
                      and not (st and st["weak"]) and any(e["key"] == "differentiation" and e["status"] != UNKNOWN for e in evid))
        if not attractive:
            return {"verdict": C.V_REJECT, "reason": f"Secondary tier (500–999/mo) without strong margin "
                                                       f"(≥{C.WATCH_TIER_MIN_MARGIN:.0%}), new-brand traction and differentiation"}
        return {"verdict": C.V_WATCH, "reason": f"Secondary watchlist: brands at 500–999/mo, margin {econ['net_margin']:.0%}"}
    blockers = [e["label"] for e in evid if e["status"] == UNKNOWN and e["key"] not in EXPECTED_UNKNOWN]
    if blockers:
        return {"verdict": C.V_WATCH, "reason": "Not verified yet: " + ", ".join(blockers)}
    if nc.get("ok") is False:
        return {"verdict": C.V_WATCH, "reason": nc["text"]}
    if st and st["weak"]:
        return {"verdict": C.V_WATCH,
                "reason": f"Thin safety margin: one bad scenario drops margin to {st['worst_single']:.0%}"}
    worst = f" · worst stress case {st['rows']['all']['margin']:.0%} margin" if st else ""
    return {"verdict": C.V_REQUEST,
            "reason": f"All checks pass · {len(nc['winning'])} new brands already selling "
                      f"{C.NEWCOMER_MIN_UNITS}+/mo{worst}"}
