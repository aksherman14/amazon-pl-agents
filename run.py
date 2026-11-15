"""Evaluate every product in reports/queue/, send GO products to Telegram
(one message each) plus a summary, then move files to reports/sent/.

  python run.py            # evaluate + send
  python run.py --dry-run  # print messages, send nothing
"""
import json
import sys
from pathlib import Path
from pl.gates import evaluate
from pl.telegram import format_product, format_summary, send

ROOT = Path(__file__).parent
QUEUE, SENT = ROOT / "reports/queue", ROOT / "reports/sent"


def main(dry: bool) -> int:
    files = sorted(QUEUE.glob("*.json"))
    if not files:
        print("Queue empty.")
        return 0
    go, rejected = 0, []
    for f in files:
        p = json.loads(f.read_text())
        if "notice" in p:  # plain message, e.g. a correction
            print(p["notice"]) if dry else send(p["notice"])
            if not dry:
                f.unlink()
            continue
        ev = evaluate(p)
        p["evaluation"] = {k: ev[k] for k in ("verdict", "fails", "warnings")}
        if ev["verdict"] == "GO":
            go += 1
            for msg in format_product(p, ev):
                print(msg, "\n" + "-" * 40) if dry else send(msg)
        else:
            rejected.append((p["name"], ev["fails"]))
            print(f"NO-GO {p['name']}: {ev['fails']}")
        if not dry:
            SENT.mkdir(parents=True, exist_ok=True)
            (SENT / f.name).write_text(json.dumps(p, indent=2))
            f.unlink()
    summary = format_summary(go, rejected)
    print(summary) if dry else send(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main("--dry-run" in sys.argv))
