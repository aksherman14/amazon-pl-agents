"""No-repeat registry and brand families.

Repeat rule: a queued product is a repeat of something already sent (GO) when it has
the same id, the same price-proof ASIN, or shares 2+ top-listing ASINs with it.
Set "resend": true in a report to send it again on purpose (e.g. an update).
"""
from __future__ import annotations
import json
from pathlib import Path
from . import config as C

SENT = Path(__file__).resolve().parent.parent / "reports/sent"


def _asins(p: dict) -> set[str]:
    return {t["asin"] for t in p.get("amazon", {}).get("top_listings", []) if t.get("asin")}


def _proof(p: dict) -> str | None:
    return (p.get("costs") or {}).get("price_proof_asin")


def load_sent(folder: Path = SENT) -> list[dict]:
    out = []
    for f in sorted(folder.glob("*.json")):
        try:
            p = json.loads(f.read_text())
        except Exception:
            continue
        if "notice" in p or str(p.get("id", "")).startswith("sample"):
            continue
        if (p.get("evaluation") or {}).get("verdict") == "GO":
            out.append(p)
    return out


def find_repeat(p: dict, sent: list[dict]) -> str | None:
    if p.get("resend"):
        return None
    a, proof = _asins(p), _proof(p)
    for s in sent:
        if s.get("id") == p.get("id"):
            return f"same id as sent '{s['name']}'"
        if proof and proof == _proof(s):
            return f"same proven listing {proof} as sent '{s['name']}'"
        shared = a & _asins(s)
        if len(shared) >= 2:
            return f"shares {len(shared)} top listings with sent '{s['name']}'"
    return None


def brand_family(p: dict) -> dict | None:
    if p.get("brand_family"):
        key = p["brand_family"]
        return {"key": key, **C.BRAND_FAMILIES.get(key, {"label": key})}
    text = f"{p.get('name', '')} {p.get('category', '')}".lower()
    for key, fam in C.BRAND_FAMILIES.items():
        if any(w in text for w in fam["keywords"]):
            return {"key": key, **fam}
    return None


def family_members(key: str, sent: list[dict]) -> list[str]:
    return [s["name"] for s in sent if (brand_family(s) or {}).get("key") == key]


def sent_index(folder: Path = SENT) -> list[dict]:
    """Compact list the scanner checks BEFORE researching a candidate."""
    return [{"id": s["id"], "name": s["name"], "proof_asin": _proof(s), "asins": sorted(_asins(s)),
             "family": (brand_family(s) or {}).get("key")} for s in load_sent(folder)]


if __name__ == "__main__":  # python -m pl.registry [report.json ...]
    import sys
    sent = load_sent()
    if len(sys.argv) == 1:
        print(json.dumps(sent_index(), indent=1))
    for path in sys.argv[1:]:
        p = json.loads(Path(path).read_text())
        print(path, "→", find_repeat(p, sent) or "new", "|", (brand_family(p) or {}).get("label", "no family"))
