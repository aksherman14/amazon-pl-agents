"""Format one Telegram message per product and send it via the Bot API."""
from __future__ import annotations
import html
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from .registry import brand_family, family_members

LIMIT = 4000  # Telegram max is 4096


def e(x) -> str:
    return html.escape(str(x), quote=False)


def link(label: str, url: str | None) -> str:
    return f'<a href="{html.escape(url)}">{e(label)}</a>' if url else e(label)


def money(x) -> str:
    return f"${x:,.2f}"


def format_product(p: dict, ev: dict, sent: list | None = None) -> list[str]:
    amz, econ, order, cash = p.get("amazon", {}), ev["economics"], ev["first_order"], ev["cash"]
    st = ev["stability"]["metrics"]
    L = []
    L.append(f"🟢 <b>{e(p['name'])}</b>  —  GO")
    L.append(f"<i>{e(p.get('category', ''))}</i>")
    if p.get("summary"):
        L.append(e(p["summary"]))

    L.append("\n<b>📊 Market</b>")
    L.append(f"Niche: ~{ev['niche_monthly_units']:,} units/mo (top 10) · top brand {e(ev['top_brand'])} {ev['top_brand_share']:.0%}")
    if amz.get("page1_similar_listings"):
        L.append(f"Similar listings on page 1: {amz['page1_similar_listings']}")
    if "sellers_now" in st:
        L.append(f"Sellers: {st['sellers_now']} now vs {st['sellers_90d_ago']} 90d ago ({st['seller_growth_90d']:+.0%})")
    L.append(f"Price now {money(st['price_now'])} · median 90d {money(st['price_median_90d'])} · 12-mo {money(st['price_median_365d'])} · max 30-day swing {st['price_max_30d_swing']:.0%}")
    if "bsr_median_90d" in st:
        L.append(f"BSR median 90d #{st['bsr_median_90d']:,} · spike ratio {st['bsr_spike_ratio']}x")
    if amz.get("search_url"):
        L.append(link("Amazon search", amz["search_url"]))
    for t in amz.get("top_listings", [])[:5]:
        L.append(f"• {link(t.get('brand') or t.get('asin'), t.get('url'))} — {money(t.get('price', 0))}, "
                 f"{t.get('reviews', 0):,} rev, {t.get('rating', '?')}★, ~{t.get('monthly_units', 0):,}/mo")

    L.append("\n<b>🛠 What to improve</b>")
    for c in ev["fixable_complaints"]:
        ev_links = " ".join(link(f"[{i + 1}]", u) for i, u in enumerate(c.get("evidence_urls", [])[:3]))
        L.append(f"• <b>{e(c['issue'])}</b> ({c.get('share', 0):.0%} of bad reviews, severity {c.get('severity', '?')}/5) → {e(c['fix'])} {ev_links}")
    for s in p.get("improved_spec", []):
        L.append(f"  ✓ {e(s)}")

    b = p.get("bundle")
    if b and b.get("items"):
        L.append("\n<b>🔗 Bundle idea</b>")
        for it in b["items"]:
            L.append(f"• {link(it['name'], it.get('source_url'))} — {e(it.get('why', ''))}"
                     + (f", +{money(it['unit_cost'])}/unit" if it.get("unit_cost") else ""))
        if b.get("notes"):
            L.append(e(b["notes"]))

    L.append("\n<b>🏭 Manufacturers</b>")
    for m in ev["manufacturers_ok"]:
        bits = [f"{money(m['unit_price'])}/u" if m.get("unit_price") else None,
                f"MOQ {m['moq']}" if m.get("moq") else None,
                f"{m['years']}y" if m.get("years") else None,
                f"audit: {m['audited_by']}" if m.get("audited_by") else None,
                f"{m['lead_days']}d lead" if m.get("lead_days") else None,
                "TA ✓" if m.get("trade_assurance") else None]
        L.append(f"• {link(m['name'], m.get('url'))} — " + ", ".join(x for x in bits if x)
                 + (f" · {link('1688', m['url_1688'])}" if m.get("url_1688") else ""))
        if m.get("notes"):
            L.append(f"  {e(m['notes'])}")

    if econ:
        L.append(f"\n<b>💰 Per unit</b> (price basis: {e(econ['price_basis'])}, factory: {e(econ['factory'])})")
        L.append(f"Sell {money(econ['sell_price'])} − landed {money(econ['landed_cost'])} − FBA {money(econ['fba_fee'])} "
                 f"− referral {money(econ['referral_fee'])} − ads {money(econ['ads'])} − returns {money(econ['returns_reserve'])}")
        L.append(f"= <b>{money(econ['net_profit'])} net</b> · margin {econ['net_margin']:.0%} · ROI {econ['roi']:.0%} · breakeven {money(econ['breakeven_price'])}")
        if "net_at_launch_ads" in econ:
            L.append(f"Launch months (ads 15%): {money(econ['net_at_launch_ads'])}/unit · extra launch ad budget {money(econ['launch_ads_extra'])}")
    if order and cash:
        L.append("\n<b>📦 First order</b>")
        L.append(f"{order['units']} units ({order['basis_daily_units']}/day × {order['days']}d + {order['buffer']:.0%} buffer)")
        L.append(f"Cash: stock {money(cash['stock'])} + samples {money(cash['samples'])} + extra launch ads {money(cash['launch_ads'])} = <b>{money(cash['total'])}</b>")

    if ev["warnings"]:
        L.append("\n<b>⚠️ Watch</b>")
        L += [f"• {e(w)}" for w in ev["warnings"]]
    r = p.get("restrictions", {})
    if r.get("can_list") is True:
        L.append(f"\n✅ Sellable on your account (checked {e(r.get('checked_on', ''))})")
    fam = brand_family(p)
    if fam:
        others = [n for n in family_members(fam["key"], sent or []) if n != p["name"]]
        L.append(f"\n🏷 <b>{e(fam['label'])}</b> — fits with {len(others)} products already sent. {e(fam.get('pitch', ''))}")
        L += [f"  • {e(n)}" for n in others[:8]]
    a = p.get("assumptions")
    if a:
        L.append(f"\n<i>Assumptions: {e(a)}</i>")
    return _chunk("\n".join(L))


def format_summary(go: int, rejected: list[tuple[str, list[str]]]) -> str:
    L = [f"<b>Scan finished:</b> {go} GO · {len(rejected)} rejected"]
    for name, fails in rejected[:15]:
        L.append(f"✗ {e(name)} — {e(fails[0])}")
    return "\n".join(L)[:LIMIT]


def _chunk(text: str) -> list[str]:
    out, cur = [], ""
    for line in text.split("\n"):
        if len(cur) + len(line) + 1 > LIMIT:
            out.append(cur)
            cur = ""
        cur += line + "\n"
    if cur.strip():
        out.append(cur)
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
