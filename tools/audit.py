"""Agent 20 — Auditor. Finds mistakes, failures and room for improvement. PROPOSES ONLY.
Nothing is changed until Ali approves a proposal by number in chat.

  python tools/audit.py          # writes research/proposals/<date>.md and queues a Telegram notice
  python tools/audit.py --dry    # print only
"""
import html
import json
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pl import coverage as CV  # noqa: E402
from pl.productdb import ProductDB  # noqa: E402

findings: list[tuple[str, str, str]] = []  # (severity, finding, proposal)


def add(sev, finding, proposal):
    findings.append((sev, finding, proposal))


def check_tests():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        add("🔴", "Test suite failing: " + r.stdout.strip().splitlines()[-1], "Fix the failing code before the next run")


def check_actions():
    try:
        out = subprocess.run(["gh", "run", "list", "-L", "15", "--json", "conclusion,displayTitle,createdAt"],
                             cwd=ROOT, capture_output=True, text=True, timeout=30).stdout
        runs = json.loads(out or "[]")
    except Exception:
        add("🟡", "Couldn't read GitHub Actions history", "Check gh access in the run environment")
        return
    bad = [r for r in runs if r.get("conclusion") == "failure"]
    if bad:
        add("🟡", f"{len(bad)} of last {len(runs)} Telegram-send runs failed (latest: {bad[0]['displayTitle'][:60]})",
            "Look at the failed run logs; if it is checkout/push races, add retries")


def check_reports():
    sent = [json.loads(f.read_text()) for f in sorted((ROOT / "reports/sent").glob("*.json"))]
    pl = [p for p in sent if "notice" not in p and p.get("track") != "wholesale" and not str(p.get("id", "")).startswith("sample")]
    if not pl:
        return
    miss = {k: sum(1 for p in pl if not any(t.get(k) for t in p.get("amazon", {}).get("top_listings", [])))
            for k in ("listed_since", "units_scope")}
    for k, n in miss.items():
        if n:
            add("🟡", f"{n}/{len(pl)} sent reports have no `{k}` on any listing",
                f"Make the scout collect `{k}` from Keepa for every competitor")
    nodiff = sum(1 for p in pl if not p.get("differentiation"))
    if nodiff:
        add("🟡", f"{nodiff}/{len(pl)} sent reports lack 'why buyers pick ours'", "Require `differentiation` before queueing")
    quoted = sum(1 for p in pl for m in p.get("manufacturers", []) if m.get("price_type") == "quoted")
    if not quoted:
        add("🔵", "No supplier price is a real quote yet — all margins are estimates",
            "When you request samples, record quoted prices so margins become verified")


def check_coverage():
    cov = CV.load()
    if not cov["categories"]:
        add("🟡", "Coverage map empty", "Run `python tools/sweep.py init`")
        return
    sm = CV.summary(cov)
    if sm["by_status"]["blocked"]:
        add("🔴", f"Blocked categories: {', '.join(sm['by_status']['blocked'])}", "Review the errors in research/coverage.json")
    stale = []
    for c in cov["categories"].values():
        cp = (c.get("last_checkpoint") or {}).get("at")
        if c["status"] in ("running", "paused") and cp and datetime.strptime(cp, "%Y-%m-%dT%H:%MZ") < datetime.utcnow() - timedelta(days=3):
            stale.append(c["name"])
    if stale:
        add("🟡", f"No progress for 3+ days: {', '.join(stale)}", "Check whether the sweep is stuck on one page")
    if sm["limitations"]:
        add("🔵", "Provider limits seen: " + "; ".join(sm["limitations"][:3]), "Consider narrower segments or a data source with a higher cap")
    if sm["asins_discovered"] == 0:
        add("🔵", "Stage A sweep has not run yet", "Start it on the next session with Chrome open")


def check_db():
    st = ProductDB().stats()
    tot, by = st["total"], st["by_status"]
    nd = by.get("needs_data", 0)
    if tot > 1000 and nd / tot > 0.2:
        add("🟡", f"{nd:,} of {tot:,} products have no sales estimate ({nd / tot:.0%})",
            "Add the Keepa 'Bought in past month' column / alternative sales source to the finder sweep")
    for reason, n in list(st["top_reject_reasons"].items())[:1]:
        if tot > 1000 and n / tot > 0.5:
            add("🔵", f"Half of all products are rejected for '{reason}'", "Filter this out in the finder query to save time and tokens")


def main(dry):
    for fn in (check_tests, check_actions, check_reports, check_coverage, check_db):
        try:
            fn()
        except Exception as ex:  # the auditor must never crash the run
            add("🟡", f"Audit step {fn.__name__} errored: {ex}", "Fix the auditor")
    today = date.today().isoformat()
    md = [f"# Audit {today} — proposals need Ali's approval", "Reply in chat: 'approve 1, 3' / 'reject 2'.", ""]
    for i, (sev, f, pr) in enumerate(findings, 1):
        md += [f"{i}. {sev} **{f}**", f"   - Proposal: {pr}", "   - Status: PENDING APPROVAL", ""]
    text = "\n".join(md) if findings else f"# Audit {today}\nNo issues found."
    if dry:
        print(text)
        return
    (ROOT / f"research/proposals/{today}.md").write_text(text)
    lines = [f"🛠 <b>Audit {today}</b> — {len(findings)} finding(s). Nothing changes until you approve.", ""]
    lines += [f"{i}. {sev} {html.escape(f)}\n   → {html.escape(pr)}" for i, (sev, f, pr) in enumerate(findings, 1)]
    lines += ["", "Reply to Claude in chat: <i>approve 1, 3</i> / <i>reject 2</i>"]
    (ROOT / f"reports/queue/audit-{today}.json").write_text(json.dumps({"notice": "\n".join(lines)[:4000]}))
    print(f"{len(findings)} findings → research/proposals/{today}.md")


if __name__ == "__main__":
    main("--dry" in sys.argv)
