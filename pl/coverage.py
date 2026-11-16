"""Persistent category coverage map + resumable segmented discovery (Ali spec §1, §12).

research/coverage.json holds one entry per category:
  {id, name, parent, root, status, segments: {"1-100": {status, page, pages_total, asins, errors}},
   sales_discovery: {status, page, asins, note}, asins_discovered, asins_checked,
   last_checkpoint, errors[], limitations[]}
Status values: not started | running | paused | completed | blocked.
Every page processed is checkpointed, so a run stopped by runtime, credits or a provider cap
resumes from the exact page next time.
"""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from . import config as C

PATH = Path(__file__).resolve().parent.parent / "research/coverage.json"
STATUSES = ("not started", "running", "paused", "completed", "blocked")

# Amazon US root categories (Keepa ids). Food/drink/clothing are excluded from the private-label track.
ROOTS = {
    3760901: "Health & Household", 3375251: "Sports & Outdoors", 1055398: "Home & Kitchen",
    228013: "Tools & Home Improvement", 2619533011: "Pet Supplies", 3760911: "Beauty & Personal Care",
    15684181: "Automotive", 1064954: "Office Products", 2617941011: "Arts, Crafts & Sewing",
    2972638011: "Patio, Lawn & Garden", 165796011: "Baby", 165793011: "Toys & Games",
    172282: "Electronics", 16310091: "Industrial & Scientific", 11091801: "Musical Instruments",
}
EXCLUDED_ROOTS = {16310101: "Grocery & Gourmet Food", 7141123011: "Clothing, Shoes & Jewelry"}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def seg_key(lo: int, hi: int) -> str:
    return f"{lo}-{hi}"


def load(path: Path = PATH) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    return {"version": 1, "created": _now(), "categories": {}, "runs": []}


def save(cov: dict, path: Path = PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cov, indent=1, sort_keys=True))


def ensure_category(cov: dict, cid: int | str, name: str, parent: int | str | None = None,
                    root: int | str | None = None) -> dict:
    cats = cov["categories"]
    k = str(cid)
    if k not in cats:
        cats[k] = {"id": cid, "name": name, "parent": parent, "root": root or cid, "status": "not started",
                   "segments": {seg_key(lo, hi): {"status": "not started", "page": 0, "pages_total": None,
                                                  "asins": 0, "errors": []} for lo, hi in C.RANK_SEGMENTS},
                   "sales_discovery": {"status": "not started", "page": 0, "asins": 0,
                                       "note": "rank > 10,000 but est. sales ≥ watch threshold"},
                   "asins_discovered": 0, "asins_checked": 0, "last_checkpoint": None,
                   "errors": [], "limitations": []}
    return cats[k]


def init_roots(cov: dict) -> dict:
    for cid, name in ROOTS.items():
        ensure_category(cov, cid, name)
    return cov


def next_task(cov: dict) -> tuple[str, str] | None:
    """(category id, segment key or 'sales') of the next unfinished unit of work, paused/running first."""
    order = {"running": 0, "paused": 1, "not started": 2}
    todo = []
    for k, c in cov["categories"].items():
        if c["status"] in ("completed", "blocked"):
            continue
        for sk, s in c["segments"].items():
            if s["status"] in order:
                todo.append((order[s["status"]], int(sk.split("-")[0]), k, sk))
        sd = c["sales_discovery"]
        if sd["status"] in order:
            todo.append((order[sd["status"]] + 0.5, 10**7, k, "sales"))
    return (todo and min(todo)[2:]) or None


def _unit(cat: dict, seg: str) -> dict:
    return cat["sales_discovery"] if seg == "sales" else cat["segments"][seg]


def checkpoint(cov: dict, cid: str, seg: str, page: int, new_asins: int, pages_total: int | None = None,
               done: bool = False) -> None:
    cat = cov["categories"][str(cid)]
    u = _unit(cat, seg)
    u.update(page=page, next_page=page + 1, status="completed" if done else "running")
    u["asins"] = u.get("asins", 0) + new_asins
    if pages_total is not None:
        u["pages_total"] = pages_total
    cat["asins_discovered"] += new_asins
    cat["status"] = "running"
    cat["last_checkpoint"] = {"segment": seg, "page": page, "at": _now()}
    units = list(cat["segments"].values()) + [cat["sales_discovery"]]
    if all(x["status"] in ("completed", "blocked") for x in units):
        cat["status"] = "completed"


def pause_all_running(cov: dict, reason: str) -> None:
    for c in cov["categories"].values():
        for u in list(c["segments"].values()) + [c["sales_discovery"]]:
            if u["status"] == "running":
                u["status"] = "paused"
        if c["status"] == "running":
            c["status"] = "paused"
            c["errors"].append(f"{_now()} paused: {reason}")


def block(cov: dict, cid: str, seg: str | None, reason: str) -> None:
    cat = cov["categories"][str(cid)]
    if seg:
        _unit(cat, seg).update(status="blocked")
        _unit(cat, seg).setdefault("errors", []).append(reason)
    else:
        cat["status"] = "blocked"
    cat["errors"].append(f"{_now()} blocked: {reason}")


def note_limitation(cov: dict, cid: str, text: str) -> None:
    lim = cov["categories"][str(cid)]["limitations"]
    if text not in lim:
        lim.append(text)


def summary(cov: dict) -> dict:
    cats = cov["categories"].values()
    by = {s: [c["name"] for c in cats if c["status"] == s] for s in STATUSES}
    segs = [u for c in cats for u in c["segments"].values()]
    nxt = next_task(cov)
    return {"by_status": by, "segments_done": sum(u["status"] == "completed" for u in segs),
            "segments_total": len(segs), "pages": sum(u.get("page", 0) for u in segs),
            "asins_discovered": sum(c["asins_discovered"] for c in cats),
            "asins_checked": sum(c["asins_checked"] for c in cats),
            "next": (f"{cov['categories'][nxt[0]]['name']} · rank {nxt[1]} · page "
                     f"{_unit(cov['categories'][nxt[0]], nxt[1]).get('page', 0) + 1}") if nxt else "all done",
            "limitations": sorted({l for c in cats for l in c["limitations"]})}


PRICE_BANDS = [(0, 15), (15, 25), (25, 40), (40, 80), (80, 10_000)]


def split_segment(cov: dict, cid: str, seg: str, bands=PRICE_BANDS) -> list[str]:
    """Provider capped the results → subdivide the rank segment by price band (dedupe happens in the DB)."""
    cat = cov["categories"][str(cid)]
    parent = cat["segments"][seg]
    parent["status"] = "completed"
    parent["split"] = True
    kids = []
    for lo, hi in bands:
        k = f"{seg}|${lo}-{hi}"
        cat["segments"].setdefault(k, {"status": "not started", "page": 0, "pages_total": None,
                                       "asins": 0, "errors": []})
        kids.append(k)
    note_limitation(cov, cid, f"segment {seg} hit provider cap → split by price")
    return kids
