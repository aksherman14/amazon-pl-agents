"""Stage A — bulk screen of discovery rows (cheap; meant for 100k–300k ASINs per sweep).
Stage B (pl.gates.evaluate) is the expensive full analysis, run only on niches that survive here.

Row (from Keepa Product Finder / Amazon pages): asin, parent, title, brand, root, cat, rank, units,
units_scope (parent|child|asin|unknown), units_source, price, reviews, weight_g, amazon_retail (bool|None)
"""
from __future__ import annotations
from . import config as C
from .productdb import ProductDB, concept_key


def screen_row(r: dict) -> tuple[str, str | None]:
    text = f"{r.get('title', '')} {r.get('cat', '')}".lower()
    brand = (r.get("brand") or "").lower().strip()
    if any(w in text for w in C.PL_EXCLUDE_WORDS):
        return "screened_out", "excluded category (food/drink/clothing/alcohol)"
    if brand in C.BIG_BRANDS:
        return "screened_out", f"big brand: {r.get('brand')}"
    if r.get("amazon_retail") is True:
        return "screened_out", "Amazon Retail sells it"
    p = r.get("price")
    if p is None:
        return "needs_data", "price unknown"
    if not (C.PRICE_MIN <= p <= C.PRICE_MAX):
        return "screened_out", f"price ${p:.2f} outside ${C.PRICE_MIN:.0f}–{C.PRICE_MAX:.0f}"
    if (r.get("weight_g") or 0) > C.MAX_SCREEN_WEIGHT_G:
        return "screened_out", f"heavy ({r['weight_g']} g)"
    u = r.get("units")
    if u is None:  # rank alone never implies sales
        return "needs_data", "no sales estimate (rank only)"
    if u >= C.MAIN_MIN_UNITS:
        return "candidate_main", None
    if u >= C.WATCH_MIN_UNITS:
        return "candidate_watch", None
    return "screened_out", f"below {C.WATCH_MIN_UNITS}/mo ({u})"


def ingest(db: ProductDB, rows: list[dict]) -> dict:
    """Screen + store a page of rows. Duplicates (ASIN / parent / concept already handled) are skipped."""
    st = {"rows": len(rows), "new": 0, "duplicates": 0, "main": 0, "watch": 0, "out": 0, "needs_data": 0}
    for r in rows:
        prev = db.seen(r["asin"], r.get("parent"), r.get("title"))
        if prev and prev["asin"] != r["asin"] and prev.get("status") in ("sent", "rejected", "analysed"):
            st["duplicates"] += 1
            db.upsert({**r, "status": "duplicate", "reason": f"same {('parent' if r.get('parent') == prev.get('parent') else 'concept')} as {prev['asin']} ({prev.get('status')})"})
            continue
        if prev and prev["asin"] == r["asin"]:
            st["duplicates"] += 1
            db.upsert({k: v for k, v in r.items() if k not in ("status", "reason")})  # refresh numbers only
            continue
        status, reason = screen_row(r)
        st["new"] += db.upsert({**r, "status": status, "reason": reason, "tier": status.replace("candidate_", "") if status.startswith("candidate") else None})
        st[{"candidate_main": "main", "candidate_watch": "watch", "screened_out": "out", "needs_data": "needs_data"}[status]] += 1
    return st


def niches(db: ProductDB) -> list[dict]:
    """Group candidates by concept; a niche is worth Stage B when ≥2 independent brands hold the tier."""
    groups: dict[str, list[dict]] = {}
    for r in db.rows.values():
        if r.get("status") in ("candidate_main", "candidate_watch"):
            groups.setdefault(r.get("concept") or concept_key(r.get("title", "")), []).append(r)
    out = []
    for ck, rs in groups.items():
        main_brands = {(x.get("brand") or "?").lower() for x in rs if (x.get("units") or 0) >= C.MAIN_MIN_UNITS}
        watch_brands = {(x.get("brand") or "?").lower() for x in rs if (x.get("units") or 0) >= C.WATCH_MIN_UNITS}
        tier = ("main" if len(main_brands) >= C.MIN_BRANDS_AT_THRESHOLD else
                "watch" if len(watch_brands) >= C.MIN_BRANDS_AT_THRESHOLD else "single")
        out.append({"concept": ck, "tier": tier, "brands_main": len(main_brands), "brands_watch": len(watch_brands),
                    "asins": [x["asin"] for x in sorted(rs, key=lambda x: -(x.get("units") or 0))],
                    "units": sum(x.get("units") or 0 for x in rs)})
    rank = {"main": 0, "watch": 1, "single": 2}
    return sorted(out, key=lambda n: (rank[n["tier"]], -n["units"]))
