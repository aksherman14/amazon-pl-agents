"""Evaluate every product in reports/queue/, send GO products to Telegram
(one message each) plus a summary, then move files to reports/sent/.

  python run.py            # evaluate + send
  python run.py --dry-run  # print messages, send nothing
"""
import json
import sys
from pathlib import Path
from pl.gates import evaluate
from pl.config import V_REQUEST, V_WATCH
from pl.telegram import format_product, format_summary, format_wholesale, format_wholesale_summary, send, send_wholesale
from pl.wholesale import evaluate_wholesale, worth_sending
from pl.config import V_CONTACT
import pl.config as C
from pl.registry import load_sent, find_repeat_rec
from pl.productdb import ProductDB

ROOT = Path(__file__).parent
QUEUE, SENT = ROOT / "reports/queue", ROOT / "reports/sent"


def main(dry: bool) -> int:
    files = sorted(QUEUE.glob("*.json"))
    if not files:
        print("Queue empty.")
        return 0
    go, watch, rejected, ws_leads, ws_rej, dups = 0, 0, [], [], [], 0
    sent = load_sent(SENT)
    db = ProductDB()
    UPD = ROOT / "reports/updates"
    CNT = ROOT / "reports/counter.json"
    counter = json.loads(CNT.read_text()) if CNT.exists() else {"P": 0, "W": 0}

    def next_ref(kind: str) -> str:  # running number Ali can reference: #20, W1 ...
        counter[kind] = counter.get(kind, 0) + 1
        if not dry:
            CNT.write_text(json.dumps(counter))
        return f"#{counter[kind]}" if kind == "P" else f"W{counter[kind]}"

    for f in files:
        p = json.loads(f.read_text())
        if "notice" in p:  # plain message, e.g. a correction
            to = send_wholesale if p.get("channel") == "wholesale" else send
            print(p["notice"]) if dry else to(p["notice"])
            if not dry:
                f.unlink()
            continue
        if p.get("track") == "wholesale":
            ev = evaluate_wholesale(p)
            p["evaluation"] = {k: ev[k] for k in ("verdict", "fails", "watch")}
            ok, why = worth_sending(ev, p)
            p["evaluation"]["sent_to_channel"] = ok
            if ok:
                p["ref"] = p.get("ref") or next_ref("W")
                ws_leads.append((f"{p.get('brand', '')} {p['name']}", ev["verdict"]))
                for msg in format_wholesale(p, ev):
                    print(msg, "\n" + "-" * 40) if dry else send_wholesale(msg)
            else:  # kept in the repo (research/wholesale-held.md), never sent
                ws_rej.append((f"{p.get('brand', '')} {p['name']}", [why]))
                if not dry:
                    with open(ROOT / "research/wholesale-held.md", "a") as fh:
                        fh.write(f"- {p.get('brand', '')} {p['name']} ({p.get('listing', {}).get('asin', '')}): {why}\n")
            if not dry:
                SENT.mkdir(parents=True, exist_ok=True)
                (SENT / f.name).write_text(json.dumps(p, indent=2))
                f.unlink()
            continue
        ev = evaluate(p)
        rec = None if p.get("resend") else find_repeat_rec(p, sent)
        if rec:  # already sent: skip — unless a Watch item has now earned Request samples
            prev = (rec[1].get("evaluation") or {}).get("verdict")
            if prev == V_WATCH and ev["verdict"] == V_REQUEST:
                p["upgraded_from"] = V_WATCH
            else:  # duplicate: skip delivery, keep discovery going; meaningful changes go to the update queue
                print(f"REPEAT {p['name']}: {rec[0]}")
                if not dry:
                    if p.get("update_note"):
                        UPD.mkdir(parents=True, exist_ok=True)
                        (UPD / f.name).write_text(json.dumps(p, indent=2))
                    f.unlink()
                dups += 1
                continue
        p["evaluation"] = {k: ev[k] for k in ("verdict", "reason", "fails", "warnings")}
        # Ali 16 Nov: share near misses, he decides. Ali 21 Nov: never over 2 lb, and a near miss
        # must have a concrete improvement (a fixable buyer complaint) or it is not worth his time.
        heavy = (p.get("weight_g") or 0) > C.MAX_PRODUCT_WEIGHT_G
        near_ok = p.get("share_anyway") and ev["fixable_complaints"] and not heavy
        if (ev["verdict"] in (V_REQUEST, V_WATCH) and not heavy) or near_ok:
            go += ev["verdict"] == V_REQUEST
            watch += ev["verdict"] == V_WATCH
            p["ref"] = p.get("ref") or next_ref("P")
            sent.append(p)
            for msg in format_product(p, ev, sent):
                print(msg, "\n" + "-" * 40) if dry else send(msg)
        else:
            rejected.append((p["name"], ev["fails"]))
            print(f"REJECT {p['name']}: {ev['fails']}")
        status = "sent" if ev["verdict"] in (V_REQUEST, V_WATCH) else "rejected"
        for t in p.get("amazon", {}).get("top_listings", []):
            if t.get("asin"):
                db.upsert({"asin": t["asin"], "parent": t.get("parent_asin"), "brand": t.get("brand"),
                           "title": p.get("concept") or p["name"], "root": p.get("root_id", "analysed")})
                db.mark(t["asin"], status, ev.get("reason"), report=p.get("id"), verdict=ev["verdict"])
        if not dry:
            SENT.mkdir(parents=True, exist_ok=True)
            (SENT / f.name).write_text(json.dumps(p, indent=2))
            f.unlink()
    if not dry:
        db.save()
    if dups:
        print(f"{dups} duplicates skipped")
    if go or watch or rejected:
        summary = format_summary(go, watch, rejected)
        print(summary) if dry else send(summary)
    if ws_leads:  # wholesale channel gets a summary only when there is something to act on
        wsum = format_wholesale_summary(ws_leads, [])
        print(wsum) if dry else send_wholesale(wsum)
    return 0


if __name__ == "__main__":
    sys.exit(main("--dry-run" in sys.argv))
