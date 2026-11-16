"""Discovery driver (Stage A). The browser step (tools/keepa_finder.js) fetches one page; this file keeps
coverage + the product DB so every run resumes from the exact checkpoint.

  python tools/sweep.py init                 # create coverage map for all root categories (keeps existing)
  python tools/sweep.py next                 # JSON task for the browser: {cid, seg, root, lo, hi, price, page}
  python tools/sweep.py ingest page.json     # page.json = {"task": {...}, "result": <kfPage output>}
  python tools/sweep.py pause "reason"       # runtime / credits / cap hit → mark PAUSED
  python tools/sweep.py block CID SEG "why"
  python tools/sweep.py niches [N]           # top niches for Stage B (full analysis)
  python tools/sweep.py status               # run summary (coverage + DB)
  python tools/sweep.py limit "Keepa tokens" # record a credit/API limit hit this run
  python tools/sweep.py report               # queue the run summary for Telegram
"""
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pl import coverage as CV  # noqa: E402
from pl.productdb import ProductDB  # noqa: E402
from pl.screen import ingest, niches  # noqa: E402


def task_for(cov, cid, seg):
    cat = cov["categories"][cid]
    if seg == "sales":
        u = cat["sales_discovery"]
        return {"cid": cid, "seg": seg, "root": cat["root"], "lo": 10001, "hi": 2_000_000,
                "salesMin": 500, "price": None, "page": u.get("next_page", 0)}
    m = re.match(r"(\d+)-(\d+)(?:\|\$(\d+)-(\d+))?", seg)
    lo, hi, plo, phi = m.groups()
    u = cat["segments"][seg]
    return {"cid": cid, "seg": seg, "root": cat["root"], "lo": int(lo), "hi": int(hi),
            "price": [int(plo), int(phi)] if plo else None, "page": u.get("next_page", 0)}


def main(a):
    cov = CV.load()
    cmd = a[0] if a else "status"
    if cmd == "init":
        CV.init_roots(cov)
    elif cmd == "next":
        t = CV.next_task(cov)
        print(json.dumps(task_for(cov, *t) if t else None))
        return
    elif cmd == "ingest":
        d = json.loads(Path(a[1]).read_text())
        t, res = d["task"], d["result"]
        db = ProductDB()
        st = ingest(db, res.get("rows", []))
        last = res.get("page", t["page"]) + 1 >= (res.get("pages") or 1)
        if res.get("capped") and t["seg"] != "sales" and "|" not in t["seg"]:
            CV.split_segment(cov, t["cid"], t["seg"])
        else:
            CV.checkpoint(cov, t["cid"], t["seg"], res.get("page", t["page"]), st["new"], res.get("pages"), done=last)
        cov["categories"][t["cid"]]["asins_checked"] += st["rows"]
        lr = cov.setdefault("last_run", {})
        for k in ("rows", "new", "duplicates", "main", "watch"):
            lr[k] = lr.get(k, 0) + st[k]
        db.save()
        print(json.dumps({"stats": st, "segment_done": last}))
    elif cmd == "pause":
        CV.pause_all_running(cov, " ".join(a[1:]) or "run limit")
    elif cmd == "block":
        CV.block(cov, a[1], a[2], " ".join(a[3:]))
    elif cmd == "niches":
        n = int(a[1]) if len(a) > 1 else 25
        print(json.dumps(niches(ProductDB())[:n], indent=1))
        return
    elif cmd == "report":  # run summary → Telegram (as a plain notice)
        from datetime import datetime
        sm, db = CV.summary(cov), ProductDB().stats()
        bs = sm["by_status"]
        run = cov.get("last_run", {})
        lines = ["📊 <b>Discovery run summary</b>",
                 f"Categories: ✅ {len(bs['completed'])} completed · ▶️ {len(bs['running']) + len(bs['paused'])} partial · "
                 f"⛔ {len(bs['blocked'])} blocked · ⏳ {len(bs['not started'])} not started",
                 f"Segments {sm['segments_done']}/{sm['segments_total']} · pages {sm['pages']}",
                 f"This run: {run.get('rows', 0):,} rows · {run.get('new', 0):,} new · {run.get('duplicates', 0):,} duplicates skipped",
                 f"Database: {db['total']:,} products · main {db['by_status'].get('candidate_main', 0):,} · "
                 f"watch {db['by_status'].get('candidate_watch', 0):,} · needs data {db['by_status'].get('needs_data', 0):,}",
                 "Rejections: " + ", ".join(f"{html.escape(k)} ({v:,})" for k, v in db["top_reject_reasons"].items()),
                 f"Limits hit: {', '.join(cov.get('limits', [])) or 'none'}",
                 f"Provider limitations: {'; '.join(sm['limitations']) or 'none recorded'}",
                 f"Next resume point: {sm['next']}"]
        out = Path(__file__).resolve().parent.parent / f"reports/queue/run-summary-{datetime.now():%Y%m%d-%H%M}.json"
        out.write_text(json.dumps({"notice": "\n".join(lines)}))
        cov["last_run"] = {}
        cov["limits"] = []
        print(out)
    elif cmd == "limit":
        cov.setdefault("limits", []).append(" ".join(a[1:]))
    elif cmd == "status":
        print(json.dumps({"coverage": CV.summary(cov), "db": ProductDB().stats()}, indent=1))
        return
    CV.save(cov)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1:])
