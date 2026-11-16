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

LIMIT = 4000  # Telegram max is 4096


def e(x) -> str:
    return html.escape(str(x), quote=False)


def link(label: str, url: str | None) -> str:
    return f'<a href="{html.escape(url)}">{e(label)}</a>' if url else e(label)


def money(x) -> str:
    return f"${x:,.0f}" if abs(x) >= 1000 else f"${x:,.2f}"


ICON = {"REQUEST SAMPLES": "🟢", "WATCH": "🟡", "REJECT": "🔴"}
EV_ICON = {"verified": "✅", "estimated": "〰️", "unknown": "❓"}


def pct(x) -> str:
    return f"{x:.0%}"


def format_product(p: dict, ev: dict, sent: list | None = None) -> list[str]:
    amz, econ, order, cash = p.get("amazon", {}), ev["economics"], ev["first_order"], ev["cash"]
    nc, ad, st = ev.get("newcomers") or {}, ev.get("ads"), ev.get("stress")
    L = []
    # ---- 1. Verdict first: what to do and why ----
    up = " ⬆️ upgraded from Watch" if p.get("upgraded_from") else ""
    L.append(f"{ICON.get(ev['verdict'], '⚪')} <b>{e(ev['verdict'])}</b>{up}")
    L.append(f"<b>{e(p['name'])}</b>")
    L.append(f"<i>{e(p.get('category', ''))}</i>")
    L.append(f"\n<b>Why:</b> {e(ev.get('reason', ''))}")
    unk = [x["label"] for x in ev.get("evidence", []) if x["status"] == "unknown"]
    if unk:
        L.append(f"<b>Still unverified:</b> {e(', '.join(unk))}")
    if p.get("summary"):
        L.append(f"\n{e(p['summary'])}")

    # ---- 2. Money ----
    if econ:
        fees = econ["fba_fee"] + econ["referral_fee"] + econ.get("inbound", 0) + econ.get("storage", 0)
        L.append(f"\n<b>💵 Per unit at {money(econ['sell_price'])}</b>")
        L.append(f"Factory + freight + duty + pack: −{money(econ['landed_cost'])}")
        L.append(f"Amazon fees: −{money(fees)} <i>(FBA {money(econ['fba_fee'])}, referral {money(econ['referral_fee'])}, "
                 f"inbound {money(econ.get('inbound', 0))}, storage {money(econ.get('storage', 0))})</i>")
        L.append(f"Ads {pct(C.TACOS)} + returns {pct(C.RETURNS_RESERVE)}: −{money(econ['ads'] + econ['returns_reserve'])}")
        L.append(f"= <b>{money(econ['net_profit'])} net · {pct(econ['net_margin'])} margin · ROI {pct(econ['roi'])}</b>")
        L.append(f"<i>Price basis: {e(econ['price_basis'])}</i>")
        if econ.get("at_lowest"):
            lo = econ["at_lowest"]
            L.append(f"Cheapest lookalike {money(lo['price'])} → {money(lo['net_profit'])} ({pct(lo['net_margin'])})")
    if order and cash:
        lasts = f" · lasts ~{st['months_to_sell']} mo" if st and st.get("months_to_sell") else ""
        L.append(f"\n<b>📦 First order:</b> {order['units']} units{lasts}")
        L.append(f"<b>Cash needed: {money(cash['total'])}</b> <i>(stock {money(cash['stock'])}, samples {money(cash['samples'])}, "
                 f"inspection {money(cash.get('inspection', 0))}, extra launch ads {money(cash['launch_ads'])})</i>")

    # ---- 3. Can a new brand win? ----
    L.append("\n<b>📈 Can a new brand win?</b>")
    mark = "❓" if nc.get("status") == "unknown" else ("✅" if nc.get("ok") else "⚠️")
    L.append(f"{mark} {e(nc.get('text', ''))}")
    L.append(f"Niche ~{ev['niche_monthly_units']:,}/mo (estimate) · top brand {e(ev['top_brand'])} {pct(ev['top_brand_share'])}")
    stm = (ev.get("stability") or {}).get("metrics") or {}
    if stm.get("price_median_90d"):
        L.append(f"Price 90d median {money(stm['price_median_90d'])} · biggest 30-day swing {pct(stm.get('price_max_30d_swing', 0))}")
    if (p.get("history") or {}).get("bsr_summary"):
        L.append(f"<i>{e(p['history']['bsr_summary'])}</i>")

    # ---- 4. Ads ----
    if ad:
        L.append("\n<b>📣 Ads</b>")
        L.append(f"Break-even: up to {money(ad['breakeven_cost_per_order'])} per ad order (ACoS {pct(ad['breakeven_acos'])}) "
                 f"· max CPC ~{money(ad['max_cpc_at_10pct'])} at 10% conversion")
        L.append(f"{EV_ICON[ad['status']]} {e(ad['text'])}")

    # ---- 5. Stress test ----
    if st:
        L.append("\n<b>🧪 Stress test</b> (net margin if things go wrong)")
        for k in ("price", "cost", "slow", "all"):
            r = st["rows"][k]
            flag = "🔴" if r["margin"] < 0.05 else "🟡" if r["margin"] < C.MIN_NET_MARGIN else "🟢"
            L.append(f"{flag} {e(r['label'])}: {money(r['net'])} ({pct(r['margin'])})")

    # ---- 6. Product ----
    L.append("\n<b>🛠 What to fix</b>")
    for c in ev["fixable_complaints"]:
        ev_links = " ".join(link(f"[{i + 1}]", u) for i, u in enumerate(c.get("evidence_urls", [])[:3]))
        L.append(f"• {e(c['issue'])} ({pct(c.get('share', 0))} of bad reviews) → <b>{e(c['fix'])}</b> {ev_links}")
    for sp in p.get("improved_spec", []):
        L.append(f"  ✓ {e(sp)}")
    b = p.get("bundle")
    if b and b.get("items"):
        L.append("\n<b>🔗 Bundle idea</b>")
        for it in b["items"]:
            L.append(f"• {link(it['name'], it.get('source_url'))} — {e(it.get('why', ''))}"
                     + (f", +{money(it['unit_cost'])}/unit" if it.get("unit_cost") else ""))

    L.append("\n<b>🏭 Factories</b> <i>(listing prices, not quotes)</i>")
    for m in ev["manufacturers_ok"]:
        bits = [f"{money(m['unit_price'])}/u" if m.get("unit_price") else None,
                f"MOQ {m['moq']}" if m.get("moq") else None,
                f"{m['years']} yrs" if m.get("years") else None]
        L.append(f"• {link(m['name'], m.get('url'))} — " + ", ".join(x for x in bits if x))

    L.append("\n<b>🛒 Competitors</b>")
    if amz.get("search_url"):
        L.append(link("Amazon search", amz["search_url"]))
    for t in [t for t in amz.get("top_listings", []) if t.get("comparable", True)][:6]:
        since = f", since {t['listed_since']}" if t.get("listed_since") else ""
        L.append(f"• {link(t.get('brand') or t.get('asin'), t.get('url'))} {money(t.get('price', 0))} · "
                 f"{t.get('reviews', 0):,} rev · ~{t.get('monthly_units', 0):,}/mo{since}")

    fam = brand_family(p)
    if fam:
        others = [n for n in dict.fromkeys(family_members(fam["key"], sent or [])) if n != p["name"]]
        L.append(f"\n🏷 <b>{e(fam['label'])}</b> — goes with {len(others)} earlier picks")

    # ---- 7. Evidence ----
    evid = ev.get("evidence", [])
    if evid:
        cnt = {k: sum(1 for x in evid if x["status"] == k) for k in EV_ICON}
        L.append(f"\n<b>🔎 Evidence</b> ✅ {cnt['verified']} verified · 〰️ {cnt['estimated']} estimated · ❓ {cnt['unknown']} unknown")
        for k in ("unknown", "estimated", "verified"):
            items = [x for x in evid if x["status"] == k]
            if items:
                L.append(f"{EV_ICON[k]} {k.capitalize()}: " + ", ".join(e(x["label"]) for x in items))
    warns = [w for w in ev["warnings"] if not w.startswith("If forced") and not w.startswith("Sellability")]
    if warns:
        L.append("\n<b>⚠️ Notes</b>")
        L += [f"• {e(w)}" for w in warns[:4]]
    return _chunk("\n".join(L))


def format_summary(go: int, watch: int, rejected: list[tuple[str, list[str]]]) -> str:
    L = [f"<b>Scan finished:</b> 🟢 {go} request samples · 🟡 {watch} watch · 🔴 {len(rejected)} rejected"]
    for name, fails in rejected[:15]:
        L.append(f"✗ {e(name)} — {e(fails[0])}")
    return "\n".join(L)[:LIMIT]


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
            return json.load(r)
    except urllib.error.HTTPError as err:
        body = err.read().decode(errors="replace")
        _fail(f"Telegram error {err.code}: {body}")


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
    L.append(f"Brand: {e(acc.get('brand') or 'not checked')} · Category: {e(acc.get('category') or 'not checked')}"
             + (f" (checked {e(acc['checked_on'])})" if acc.get("checked_on") else ""))
    L.append("\n<b>🏢 Where to buy</b>")
    if sup.get("name"):
        L.append(f"• {link(sup['name'], sup.get('url'))}" + (f" — {e(sup['notes'])}" if sup.get("notes") else ""))
    for n in ev["notes"]:
        L.append(f"• {e(n)}")
    if p.get("why"):
        L.append(f"\n{e(p['why'])}")
    L.append("━━━━━━━━━━━━━━━━━━")
    return _chunk("\n".join(L))


def format_wholesale_summary(leads: list[tuple[str, str]], rejected: list[tuple[str, list[str]]]) -> str:
    L = ["<b>🏪 Wholesale scan:</b> " + f"{len(leads)} leads · {len(rejected)} rejected"]
    L += [f"{'🔵' if v == C.V_CONTACT else '🟡'} {e(n)}" for n, v in leads]
    L += [f"✗ {e(n)} — {e(f[0])}" for n, f in rejected[:10]]
    return "\n".join(L)[:LIMIT]
