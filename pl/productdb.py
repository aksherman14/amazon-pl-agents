"""Persistent product database (Ali spec §2). Every ASIN ever screened, with status + reason, so nothing
is analysed twice and rejected products keep their reason.

Stored as gzip JSONL shards per root category: research/db/<root_id>.jsonl.gz (git-friendly: only shards
that changed are rewritten). Record fields:
  asin, parent, root, cat, brand, title, concept, rank, units, units_scope (parent|child|asin|unknown),
  units_source, price, reviews, amazon_retail, status, reason, tier, first_seen, last_checked, sent_on
status: screened_out | candidate_main | candidate_watch | analysed | rejected | sent | update_queued
"""
from __future__ import annotations
import gzip
import json
import re
from datetime import date
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "research/db"
FINAL = {"rejected", "sent", "screened_out", "analysed"}


def concept_key(title: str) -> str:
    """Colour/size/count/marketing words stripped → product concept."""
    t = (title or "").lower()
    t = re.split(r"[,(|–—-]\s", t)[0]
    t = re.sub(r"\b(\d+(\.\d+)?\s?(pack|pcs|pc|count|ct|oz|ml|in|inch|cm|mm|ft|lb|lbs|set|piece|pieces)s?)\b", " ", t)
    t = re.sub(r"\b(black|white|grey|gray|blue|red|green|pink|beige|purple|brown|small|medium|large|xl|xxl|s|m|l|"
               r"men|women|womens|mens|unisex|new|upgraded|premium|professional|2026|2025)\b", " ", t)
    words = [w for w in re.findall(r"[a-z]+", t) if len(w) > 2 and w not in {"for", "with", "and", "the"}]
    return " ".join(sorted(set(words[:6])))


class ProductDB:
    def __init__(self, folder: Path = DIR):
        self.dir = folder
        self.rows: dict[str, dict] = {}
        self.dirty: set[str] = set()
        for f in sorted(folder.glob("*.jsonl.gz")):
            with gzip.open(f, "rt") as fh:
                for line in fh:
                    r = json.loads(line)
                    self.rows[r["asin"]] = r
        self._index()

    def _index(self):
        self.by_parent, self.by_concept = {}, {}
        for r in self.rows.values():
            if r.get("parent"):
                self.by_parent.setdefault(r["parent"], set()).add(r["asin"])
            if r.get("concept"):
                self.by_concept.setdefault(r["concept"], set()).add(r["asin"])

    # ---- no-repeat lookups ----
    def seen(self, asin: str, parent: str | None = None, title: str | None = None) -> dict | None:
        """Return the earlier record if this ASIN, its parent, or its concept was already handled."""
        if asin in self.rows and self.rows[asin].get("status") in FINAL | {"candidate_main", "candidate_watch"}:
            return self.rows[asin]
        if parent and parent in self.by_parent:
            return self.rows[next(iter(self.by_parent[parent]))]
        ck = concept_key(title or "")
        for a in self.by_concept.get(ck, ()):
            if self.rows[a].get("status") in {"sent", "analysed", "rejected"}:
                return self.rows[a]
        return None

    def upsert(self, r: dict) -> bool:
        """Insert or merge. Returns True if the ASIN is new."""
        today = date.today().isoformat()
        r = dict(r)
        r.setdefault("concept", concept_key(r.get("title", "")))
        old = self.rows.get(r["asin"])
        new = old is None
        if old:
            keep_status = old.get("status") in {"sent", "rejected", "analysed"} and r.get("status") in (None, "screened_out", "candidate_main", "candidate_watch")
            merged = {**old, **{k: v for k, v in r.items() if v is not None}}
            if keep_status:
                merged["status"], merged["reason"] = old["status"], old.get("reason")
            r = merged
        else:
            r["first_seen"] = today
        r["last_checked"] = today
        self.rows[r["asin"]] = r
        self.dirty.add(str(r.get("root", "unknown")))
        if r.get("parent"):
            self.by_parent.setdefault(r["parent"], set()).add(r["asin"])
        self.by_concept.setdefault(r["concept"], set()).add(r["asin"])
        return new

    def mark(self, asin: str, status: str, reason: str | None = None, **extra) -> None:
        r = self.rows.setdefault(asin, {"asin": asin})
        r.update(status=status, reason=reason, last_checked=date.today().isoformat(), **extra)
        self.dirty.add(str(r.get("root", "unknown")))

    def save(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        for root in self.dirty:
            rows = sorted((r for r in self.rows.values() if str(r.get("root", "unknown")) == root),
                          key=lambda r: r["asin"])
            with gzip.open(self.dir / f"{root}.jsonl.gz", "wt") as fh:
                for r in rows:
                    fh.write(json.dumps(r, separators=(",", ":")) + "\n")
        self.dirty.clear()

    def stats(self) -> dict:
        out: dict[str, int] = {}
        for r in self.rows.values():
            out[r.get("status", "?")] = out.get(r.get("status", "?"), 0) + 1
        reasons: dict[str, int] = {}
        for r in self.rows.values():
            if r.get("status") in ("screened_out", "rejected") and r.get("reason"):
                k = r["reason"].split(":")[0]
                reasons[k] = reasons.get(k, 0) + 1
        return {"total": len(self.rows), "by_status": out,
                "top_reject_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1])[:10])}
