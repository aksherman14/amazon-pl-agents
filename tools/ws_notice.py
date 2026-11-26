"""Build wholesale-channel notices for open listings Ali can source himself (retail/online stores).
Usage: python tools/ws_notice.py /tmp/ws.json   -> writes reports/queue/ws-<asin>.json (channel=wholesale) and bumps W counter."""
import json, sys, html
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
CNT = ROOT / "reports/counter.json"
e = lambda s: html.escape(str(s), quote=False)

def max_buy(price, fba):
    after = price * (1 - 0.15 - 0.03) - fba - 0.90          # referral, returns, prep/inbound/freight
    return round(after, 2), round(min(after, after - 0.15 * price + 0.0), 2)

items = json.load(open(sys.argv[1]))
cnt = json.loads(CNT.read_text())
for it in items:
    cnt["W"] = cnt.get("W", 0) + 1
    ref = f"W{cnt['W']}"
    be, mb = max_buy(it["price"], it["fba"])
    url = f"https://www.amazon.com/dp/{it['asin']}"
    L = ["▬▬▬▬▬▬▬▬▬▬▬▬▬▬", f"<b>{ref}</b> 🏪 <b>EXISTING LISTING — OPEN FOR YOU</b>", "▬▬▬▬▬▬▬▬▬▬▬▬▬▬",
         f"<b>{e(it['brand'])} — {e(it['title'])}</b>", f"<i>{e(it['category'])}</i>",
         f'<a href="{url}">{it["asin"]}</a> · Buy Box ${it["price"]:.2f} · ~{it["units"]:,}/mo · rank {e(it.get("rank","?"))}',
         "", "<b>✅ Seller Central check</b> (Afia Market Place, " + it.get("checked", "25 Nov") + "): New condition open, no brand/category approval",
         f"<b>👥 Other sellers</b> (not Amazon, not brand): {len(it['sellers'])} — {e(', '.join(it['sellers']))}",
         "", "<b>💵 What you can pay</b>",
         f"After 15% fee, ~${it['fba']:.2f} FBA (est.), prep/freight $0.90, 3% returns: break-even ${be:.2f}",
         f"<b>Max buy ≈ ${mb:.2f}/unit</b> for 15% margin",
         "", f"<b>🛒 Where to look</b>: {e(it['where'])}"]
    if it.get("note"):
        L.append(f"⚠️ {e(it['note'])}")
    L.append(f"🔚 END {ref}")
    (ROOT / f"reports/queue/ws-{it['asin']}.json").write_text(json.dumps({"notice": "\n".join(L), "channel": "wholesale"}))
    print(ref, it["asin"], be, mb)
CNT.write_text(json.dumps(cnt))
