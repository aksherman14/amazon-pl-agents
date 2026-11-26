"""Format one Telegram message per product and send it via the Bot API."""
from __future__ import annotations
import html
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from .registry import brand_family, family_members
from . import config as C

LIMIT = 3800  # Telegram max is 4096; leaves room for the product separator frame


def e(x) -> str:
    return html.escape(str(x), quote=False)


def link(label: str, url: str | None) -> str:
    return f'<a href="{html.escape(url)}">{e(label)}</a>' if url else e(label)


def money(x) -> str:
    return f"${x:,.0f}" if abs(x) >= 1000 else f"${x:,.2f}"


ICON = {"REQUEST SAMPLES": "🟢", "WATCH": "🟡", "REJECT": "🟠", "NEAR MISS": "🟠"}
EV_ICON = {"verified": "✅", "estimated": "〰️", "unknown": "❓"}


def pct(x) -> str:
    return f"{x:.0%}"


def format_product(p: dict, ev: dict, sent: list | None = None) -> list[str]:
    amz, econ, order, cash = p.get("amazon", {}), ev["economics"], ev["first_order"], ev["cash"]
    nc, ad, st, sc = ev.get("newcomers") or {}, ev.get("ads"), ev.get("stress"), ev.get("scenarios")
    evid = {x["key"]: x for x in ev.get("evidence", [])}
    L = []
    # ---- 1. Recommendation ----
    up = " ⬆️ upgraded from Watch" if p.get("upgraded_from") else ""
    tier = {"main": "main list", "secondary": "secondary watchlist"}.get(ev.get("tier"), "")
    vlabel = "NEAR MISS — your call" if ev["verdict"] == "REJECT" else ev["verdict"]
    L.append(f"{ICON.get(ev['verdict'], '⚪')} <b>{e(vlabel)}</b>{up} · {e(tier)} · confidence {e(ev.get('confidence', '?'))}")
    if ev["verdict"] == "REJECT":
        L.append("<b>Fails:</b> " + e("; ".join(ev["fails"][:4])))
    L.append(f"<b>{e(p['name'])}</b>")
    mr = amz.get("main_rank") or {}
    L.append(f"<i>{e(p.get('category', ''))}</i>" + (f" · #{mr['rank']:,} in {e(mr.get('category', ''))}" if mr.get("rank") else ""))
    if p.get("customer"):
        L.append(f"👤 {e(p['customer'])}")
    L.append(f"\n<b>Why:</b> {e(ev.get('reason', ''))}")
    unk = [x["label"] for x in ev.get("evidence", []) if x["status"] == "unknown"]
    if unk:
        L.append(f"<b>Still unverified:</b> {e(', '.join(unk))}")
    if p.get("differentiation"):
        L.append(f"<b>Why buyers would pick ours:</b> {e(p['differentiation'])}")
    # ---- 1b. What we improve (Ali 2026-11-21: improvement is the focus) ----
    L.append("\n<b>🛠 WHAT WE IMPROVE</b>")
    if not ev["fixable_complaints"]:
        L.append("⚠️ No buyer complaint found to fix yet")
    for c in ev["fixable_complaints"]:
        ev_links = " ".join(link(f"[{i + 1}]", u) for i, u in enumerate(c.get("evidence_urls", [])[:3]))
        freq = (f"{pct(c['share'])} of bad reviews" if c.get("share") else "frequency not counted — from Amazon review summary") + (f", n={c['sample_size']}" if c.get("sample_size") else "")
        L.append(f"• {e(c['issue'])} ({freq}) → <b>{e(c['fix'])}</b> {ev_links}")
        extra = [f"manufacturable: {e(c['manufacturable'])}" if c.get("manufacturable") else None,
                 f"+{money(c['added_cost'])} quoted" if c.get("added_cost") else "added cost: not quoted",
                 f"test: {e(c['sample_test'])}" if c.get("sample_test") else None]
        L.append("  <i>" + " · ".join(x for x in extra if x) + "</i>")
    for sp in p.get("improved_spec", []):
        L.append(f"  ✓ {e(sp)}")

    # ---- 2. Demand & competition ----
    L.append("\n<b>📈 Demand & competition</b> <i>(estimates, last 30 days)</i>")
    L.append(f"Brands at {C.MAIN_MIN_UNITS:,}+/mo: {len(ev.get('brands_main', []))} ({e(', '.join(ev.get('brands_main', [])[:5]) or '—')})")
    L.append(f"Brands at {C.WATCH_MIN_UNITS}+/mo: {len(ev.get('brands_watch', []))}")
    L.append(f"Top brand share {pct(ev['top_brand_share'])} ({e(ev['top_brand'])}) · Amazon Retail: "
             + ("❓ unknown" if ev.get("amazon_retail") is None else "❌ sells it" if ev["amazon_retail"] else "✅ not selling"))
    mark = "❓" if nc.get("status") == "unknown" else ("✅" if nc.get("ok") else "⚠️")
    L.append(f"{mark} {e(nc.get('text', ''))}")
    stm = (ev.get("stability") or {}).get("metrics") or {}
    if stm.get("price_median_90d"):
        L.append(f"Price 90d median {money(stm['price_median_90d'])} · biggest 30-day swing {pct(stm.get('price_max_30d_swing', 0))}")
    if (p.get("history") or {}).get("bsr_summary"):
        L.append(f"<i>{e(p['history']['bsr_summary'])}</i>")

    # ---- 3. Money ----
    if econ:
        quoted = evid.get("costs_quoted", {}).get("status") == "verified"
        L.append(f"\n<b>💵 Per unit at {money(econ['sell_price'])}</b>" + ("" if quoted else " <i>(ESTIMATE — costs not quoted yet)</i>"))
        fees = econ["fba_fee"] + econ["referral_fee"] + econ.get("inbound", 0) + econ.get("storage", 0)
        L.append(f"Landed (factory + freight + duty + pack): −{money(econ['landed_cost'])}")
        L.append(f"Amazon fees: −{money(fees)} <i>(FBA {money(econ['fba_fee'])}, referral {money(econ['referral_fee'])}, "
                 f"inbound {money(econ.get('inbound', 0))}, storage {money(econ.get('storage', 0))})</i>")
        L.append(f"Returns {pct(C.RETURNS_RESERVE)}: −{money(econ['returns_reserve'])}")
        L.append(f"Profit before ads: <b>{money(econ['profit_before_ads'])}</b>")
        L.append(f"Ads {pct(C.TACOS)}: −{money(econ['ads'])} → <b>{money(econ['net_profit'])} net · {pct(econ['net_margin'])} margin · ROI {pct(econ['roi'])}</b>")
        L.append(f"<i>Price basis: {e(econ['price_basis'])}</i>")
        if econ.get("at_lowest"):
            lo = econ["at_lowest"]
            L.append(f"Cheapest lookalike {money(lo['price'])} → {money(lo['net_profit'])} ({pct(lo['net_margin'])})")
    if ad:
        L.append(f"Ads break-even: {money(ad['breakeven_cost_per_order'])}/order (ACoS {pct(ad['breakeven_acos'])}) · "
                 f"max CPC ~{money(ad['max_cpc_at_10pct'])} at 10% conv. {EV_ICON[ad['status']]} {e(ad['text'])}")

    # ---- 4. Cash ----
    if order and cash:
        L.append(f"\n<b>📦 First order:</b> {order['units']} units")
        L.append(f"<b>Cash: {money(cash['total'])}</b> <i>(stock {money(cash['stock'])}, samples {money(cash['samples'])}, "
                 f"inspection {money(cash.get('inspection', 0))}, extra launch ads {money(cash['launch_ads'])})</i>")
    if sc:
        L.append(f"<i>Our sales — assumptions, not forecasts (vs typical competitor {sc['competitor_daily']}/day):</i>")
        L.append(" · ".join(f"{k} {r['monthly_units']}/mo → {money(r['monthly_profit'])}/mo" for k, r in sc["rows"].items()))
        ro = sc.get("reorder")
        if ro:
            L.append(f"Reorder: order 2 on ~day {ro['reorder_on_day']} (lead {ro['lead_days']} d), cash ~{money(ro['cash'])}"
                     + (f" ⚠️ {e(ro['note'])}" if ro.get("note") else ""))

    # ---- 5. Stress ----
    if st:
        L.append("\n<b>🧪 Stress test</b> (net margin)")
        for k in ("price", "cost", "slow", "all"):
            r = st["rows"][k]
            flag = "🔴" if r["margin"] < 0.05 else "🟡" if r["margin"] < C.MIN_NET_MARGIN else "🟢"
            L.append(f"{flag} {e(r['label'])}: {money(r['net'])} ({pct(r['margin'])})")

    b = p.get("bundle")
    if b and b.get("items"):
        L.append("\n<b>🔗 Bundle / variation</b>")
        for it in b["items"]:
            bits = [e(it.get("why", "")), f"+{money(it['unit_cost'])}/unit" if it.get("unit_cost") else None,
                    f"packaging: {e(it['packaging'])}" if it.get("packaging") else None,
                    f"inventory: {e(it['inventory'])}" if it.get("inventory") else None,
                    f"verify: {e(it['policy'])}" if it.get("policy") else None]
            L.append(f"• {link(it['name'], it.get('source_url'))} — " + " · ".join(x for x in bits if x))

    mfrs = ev["manufacturers_ok"]
    L.append(f"\n<b>🏭 Supplier candidates</b> <i>(not verified factories)</i>")
    if len(mfrs) < 2:
        L.append(f"⚠️ Sourcing gap: only {len(mfrs)} candidate(s)")
    for m in mfrs:
        bits = [f"{money(m['unit_price'])}/u {m.get('price_type', 'advertised')}" if m.get("unit_price") else None,
                f"MOQ {m['moq']}" if m.get("moq") else None, f"{m['years']} yrs" if m.get("years") else None,
                f"sample {money(m['sample_cost'])}" if m.get("sample_cost") else None,
                f"{m['lead_days']} d lead" if m.get("lead_days") else None]
        L.append(f"• {link(m['name'], m.get('url'))} — " + ", ".join(x for x in bits if x))
        if m.get("capability_evidence"):
            L.append(f"  <i>capability: {e(m['capability_evidence'])}</i>")
        if m.get("test_reports"):
            L.append(f"  <i>tests: {e(m['test_reports'])}</i>")
    L.append("<i>Next: request 2+ samples, compare against the checklist, pre-shipment inspection before paying balance.</i>")

    L.append("\n<b>🛒 Competitors</b>")
    if amz.get("search_url"):
        L.append(link("Amazon search", amz["search_url"]))
    for t in [t for t in amz.get("top_listings", []) if t.get("comparable", True)][:6]:
        since = f", since {t['listed_since']}" if t.get("listed_since") else ""
        scope = f" ({t['units_scope']})" if t.get("units_scope") else ""
        L.append(f"• {link(t.get('brand') or t.get('asin'), t.get('url'))} {money(t.get('price', 0))} · "
                 f"{t.get('reviews', 0):,} rev · ~{t.get('monthly_units', 0):,}/mo{scope}{since}")

    # ---- 7. Restrictions, brand, risks ----
    r = p.get("restrictions", {})
    comp = p.get("compliance", {})
    L.append("\n<b>🔐 Restrictions</b>")
    L.append("Selling eligibility: " + ("✅ checked" if r.get("can_list") is True else "⏳ PENDING (seller account)"))
    for k, lab in (("claims_check", "Claims"), ("fda_class", "FDA"), ("ip_check", "IP")):
        L.append(f"{lab}: {e(comp.get(k) or 'not checked')}")
    L.append("<i>Preliminary desk check — not legal clearance.</i>")

    fam = brand_family(p)
    bf = p.get("brand_fit") or {}
    if fam:
        others = [n for n in dict.fromkeys(family_members(fam["key"], sent or [])) if n != p["name"]]
        L.append(f"\n🏷 <b>{e(fam['label'])}</b> — goes with {len(others)} earlier picks"
                 + (f": {e('; '.join(o.split(' — ')[0] for o in others[:5]))}" if others else ""))
    elif bf:
        L.append("\n🏷 <b>Brand fit</b>: separate brand needed" if bf.get("separate_brand") else "\n🏷 <b>Brand fit</b>")
    if bf:
        L.append(f"Same customer: {'yes' if bf.get('same_customer') else 'no'} · same use: {'yes' if bf.get('same_use') else 'no'}"
                 + (f" · {e(bf['note'])}" if bf.get("note") else ""))

    risks = list(p.get("risks", [])) + [w for w in ev["warnings"] if not w.startswith(("If forced", "Sellability"))]
    if risks:
        L.append("\n<b>⚠️ Main risks</b>")
        L += [f"• {e(w)}" for w in risks[:5]]

    if evid:
        cnt = {k: sum(1 for x in evid.values() if x["status"] == k) for k in EV_ICON}
        L.append(f"\n<b>🔎 Evidence</b> ✅ {cnt['verified']} · 〰️ {cnt['estimated']} · ❓ {cnt['unknown']}")
        for k in ("unknown", "estimated", "verified"):
            items = [x for x in evid.values() if x["status"] == k]
            if items:
                L.append(f"{EV_ICON[k]} {k.capitalize()}: " + ", ".join(e(x["label"]) for x in items))
    return _frame(_chunk("\n".join(L)), p["name"], ICON.get(ev["verdict"], "⚪"), p.get("ref", ""))


def format_summary(go: int, watch: int, rejected: list[tuple[str, list[str]]]) -> str:
    L = [f"<b>Scan finished:</b> 🟢 {go} request samples · 🟡 {watch} watch · 🔴 {len(rejected)} rejected"]
    for name, fails in rejected[:15]:
        L.append(f"✗ {e(name)} — {e(fails[0])}")
    return "\n".join(L)[:LIMIT]


SEP = "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬"


def _frame(parts: list[str], name: str, icon: str, ref: str = "") -> list[str]:
    """Clear separator around every product so messages never look mixed together.
    Each part carries the product name + part number; the last part ends with an END line."""
    n, short = len(parts), e(name[:60])
    tag = f"<b>{e(ref)}</b> " if ref else ""
    out = []
    for i, body in enumerate(parts, 1):
        head = f"{SEP}\n{tag}{icon} <b>{short}</b>" + (f" · part {i}/{n}" if n > 1 else "") + f"\n{SEP}\n"
        if i > 1:
            body = head + body
        elif n > 1:
            body = body.replace("\n", f" · part 1/{n}\n", 1)
            body = SEP + "\n" + tag + body
        else:
            body = SEP + "\n" + tag + body
        if i == n:
            body += f"\n{SEP}\n🔚 <b>END {e(ref)}</b> · {short}\n{SEP}"
        out.append(body)
    return out


def _chunk(text: str) -> list[str]:
    """Split on section breaks (blank lines) so a section never splits across messages."""
    out, cur = [], ""
    for sec in text.split("\n\n"):
        piece = sec + "\n\n"
        if len(cur) + len(piece) > LIMIT and cur:
            out.append(cur.strip())
            cur = ""
        while len(piece) > LIMIT:  # one huge section: hard split on lines
            cut = piece.rfind("\n", 0, LIMIT)
            out.append(piece[:cut])
            piece = piece[cut + 1:]
        cur += piece
    if cur.strip():
        out.append(cur.strip())
    return out


def send_wholesale(text: str) -> dict | None:
    """Existing-brand / wholesale leads go ONLY to their own bot + chat (TELEGRAM_EX_BRANDS_*).
    Held (never mixed into the main chat) until the Amazon seller account is live again."""
    from pl.config import SELLER_ACCOUNT_ACTIVE
    token = (os.environ.get("TELEGRAM_EX_BRANDS_BOT_TOKEN") or "").strip()
    cid = (os.environ.get("TELEGRAM_EX_BRANDS_CHAT_ID") or "").strip()
    if not SELLER_ACCOUNT_ACTIVE or not token or not cid:
        why = "seller account not live" if not SELLER_ACCOUNT_ACTIVE else "no TELEGRAM_EX_BRANDS secrets"
        print(f"HOLD ({why}):", text[:80].replace("\n", " "))
        from pathlib import Path
        with open(Path(__file__).resolve().parent.parent / "research/wholesale-held.md", "a") as fh:
            fh.write("\n---\n" + text + "\n")
        return None
    return send(text, token=token, chat_id=cid)


def send(text: str, token: str | None = None, chat_id: str | None = None) -> dict:
    token = (token or os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_id = (chat_id or os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat_id:
        _fail("Missing secret: " + ", ".join(
            n for n, v in (("TELEGRAM_BOT_TOKEN", token), ("TELEGRAM_CHAT_ID", chat_id)) if not v))
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                                   "disable_web_page_preview": "true"}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            res = json.load(r)
        _log_message(res, token, text)
        return res
    except urllib.error.HTTPError as err:
        body = err.read().decode(errors="replace")
        _fail(f"Telegram error {err.code}: {body}")


def _log_message(res: dict, token: str, text: str) -> None:
    """Keep every sent message_id so old reports can later be edited (✅ checked) or deleted."""
    try:
        from pathlib import Path
        mid = (res.get("result") or {}).get("message_id")
        chan = "ex" if token == (os.environ.get("TELEGRAM_EX_BRANDS_BOT_TOKEN") or "").strip() else "main"
        import re as _re
        ref = (_re.search(r"#(\d+)|\bW\d+", text) or [None])[0]
        with open(Path(__file__).resolve().parent.parent / "reports/message_log.jsonl", "a") as fh:
            fh.write(json.dumps({"chan": chan, "id": mid, "ref": ref, "head": text[:60]}) + "\n")
    except Exception as err:  # logging must never break a send
        print("message log failed:", err)


def _fail(msg: str):
    print(f"::error::{msg}", flush=True)   # shows as a GitHub Actions annotation
    raise SystemExit(1)


def format_wholesale(p: dict, ev: dict) -> list[str]:
    icon = {C.V_CONTACT: "🔵", C.V_WATCH: "🟡"}.get(ev["verdict"], "🔴")
    Ls, acc, sup = p.get("listing", {}), p.get("access", {}), p.get("supplier") or {}
    kind = "🍯 WHOLESALE FOOD LEAD" if ev.get("is_food") else "🏪 WHOLESALE LEAD"
    L = ["━━━━━━━━━━━━━━━━━━", f"<b>{kind}</b> — resell an existing brand", "━━━━━━━━━━━━━━━━━━",
         f"{icon} <b>{e(ev['verdict'])}</b>",
         f"<b>{e(p.get('brand', ''))} — {e(p['name'])}</b>", f"<i>{e(p.get('category', ''))}</i>"]
    if ev["watch"]:
        L.append(f"\n<b>Check first:</b> {e('; '.join(ev['watch']))}")
    L.append("\n<b>📦 Listing</b>")
    L.append(f"{link(Ls.get('asin', 'Amazon'), Ls.get('url'))} · Buy Box {money(Ls.get('buybox_avg90') or Ls.get('price') or 0)} (90d avg)")
    L.append(f"~{Ls.get('monthly_units', 0):,}/mo · {Ls.get('fba_sellers', '?')} FBA sellers → ~{ev['per_seller'] or '?'}/mo each"
             + (f" · Amazon Buy Box {Ls['amazon_buybox_share']:.0%}" if Ls.get("amazon_buybox_share") is not None else ""))
    if Ls.get("price_swing_90d") is not None:
        L.append(f"Price swing 90d: {Ls['price_swing_90d']:.0%}")
    mb = ev["max_buy"]
    if mb:
        L.append("\n<b>💵 What you can pay</b>")
        L.append(f"After Amazon fees, prep, freight, returns: {money(mb['after_fees'])}/unit")
        L.append(f"<b>Max buy price: {money(mb['max_buy'])}</b> ({mb['pct_of_price']:.0%} of Buy Box) for "
                 f"{C.WS_MIN_MARGIN:.0%} margin / {C.WS_MIN_ROI:.0%} ROI")
    if ev["econ"]:
        x = ev["econ"]
        L.append(f"At quoted {money(x['buy'])}: {money(x['net'])} net · {x['margin']:.0%} margin · ROI {x['roi']:.0%}")
    L.append("\n<b>🔑 Can you sell it?</b>")
    L.append(f"Approval likelihood: <b>{e(ev.get('likelihood', 'unknown'))}</b>")
    L.append(f"Brand: {e(acc.get('brand') or 'not checked')} · Category: {e(acc.get('category') or 'not checked')}"
             + (f" (checked {e(acc['checked_on'])})" if acc.get("checked_on") else ""))
    L.append("\n<b>🏢 Where to buy</b> <i>(authorised sources only — you contact them)</i>")
    for s_ in (p.get("suppliers") or ([sup] if sup.get("name") else [])):
        bits = [e(s_.get("type", "")), "authorised ✅" if s_.get("authorised") is True else "authorised ❓",
                f"MOQ {e(s_['moq'])}" if s_.get("moq") else None,
                f"needs {e(s_['requirements'])}" if s_.get("requirements") else None]
        L.append(f"• {link(s_['name'], s_.get('url'))} — " + " · ".join(x for x in bits if x))
        if s_.get("ask") or s_.get("notes"):
            L.append(f"  <i>Ask: {e(s_.get('ask') or s_.get('notes'))}</i>")
    for n in ev["notes"]:
        L.append(f"• {e(n)}")
    if p.get("why"):
        L.append(f"\n{e(p['why'])}")
    L.append("━━━━━━━━━━━━━━━━━━")
    return _frame(_chunk("\n".join(L)), p["name"], "🏪", p.get("ref", ""))


def format_wholesale_summary(leads: list[tuple[str, str]], rejected: list[tuple[str, list[str]]]) -> str:
    L = ["<b>🏪 Wholesale scan:</b> " + f"{len(leads)} lead(s) worth your time"]
    L += [f"{'🔵' if v == C.V_CONTACT else '🟡'} {e(n)}" for n, v in leads]
    L += [f"✗ {e(n)} — {e(f[0])}" for n, f in rejected[:10]]
    return "\n".join(L)[:LIMIT]
