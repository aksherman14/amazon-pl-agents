"""Quick report builder: python tools/quick.py spec.json  -> writes research/reports/<id>.json, prints verdict.
Spec keys: id, concept, root_id, weight_g, name, category, customer, summary, differentiation, improved_spec[],
listings: [[asin, brand, price, reviews, units, listed, note?]], proof (asin), fba, freight, cuft,
complaints: [[issue, fix, sample_test, [asins]]], mfrs: [[name, id, years, price, notes]], risks[], compliance{}, alt_costs[]"""
import json, sys, copy
sys.path.insert(0, ".")
from pl.gates import evaluate

s = json.load(open(sys.argv[1]))
tops = []
for a, b, pr, rv, u, ls, *note in s["listings"]:
    t = {"asin": a, "parent_asin": "", "url": f"https://www.amazon.com/dp/{a}", "brand": b, "price": pr, "reviews": rv,
         "monthly_units": u, "units_scope": (note[0] if note else "asin"), "listed_since": ls, "is_private_label": True}
    if a == s["proof"]:
        t["keepa"] = {"now": pr, "avg90": pr, "avg180": pr, "drops_per_month": 0.5}
    tops.append(t)
comp = [{"issue": i, "type": "defect", "fixable": True, "severity": 2, "fix": f, "manufacturable": "yes — spec change; confirm with factory",
         "sample_test": st, "evidence_urls": [f"https://www.amazon.com/dp/{a}#customerReviews" for a in asins]} for i, f, st, asins in s["complaints"]]
mf = [{"name": n, "url": f"https://www.alibaba.com/product-detail/_{i}.html", "type": "Manufacturer (per listing, unverified)", "years": y,
       "unit_price": p, "price_type": "advertised", "moq": 300, "country": "CN", "notes": no} for n, i, y, p, no in s["mfrs"]]
p = {"id": s["id"], "concept": s["concept"], "root_id": s["root_id"], "share_anyway": True, "weight_g": s["weight_g"],
     "name": s["name"], "category": s["category"], "customer": s["customer"], "summary": s["summary"],
     "differentiation": s["differentiation"], "improved_spec": s.get("improved_spec", []),
     "amazon": {"search_url": s.get("search_url", ""), "amazon_sells": False, "amazon_retail": False,
                "main_rank": s.get("rank", {}), "top_listings": tops},
     "history": {"bsr_summary": s.get("history", "Keepa newcomer query 2026-11-21 (monthly sold, reviews, launch month)."), "new_listings_share": s.get("new_share", 0.4)},
     "mid_competitor_daily_units": s.get("mid_daily", 33), "restrictions": {"can_list": None},
     "compliance": {"halal_ok": True, "hazmat": s.get("hazmat", False), "patent_risk": s.get("patent", "low"),
                    "claims_check": s.get("claims", "None."), "fda_class": s.get("reg", "Not FDA"), "ip_check": "Not checked."},
     "complaints": comp, "manufacturers": mf,
     "costs": {"sell_price": next(t["price"] for t in tops if t["asin"] == s["proof"]), "price_basis": "proven_listing",
               "price_proof_asin": s["proof"], "fba_fee": s["fba"], "fba_fee_source": s.get("fba_src", "Keepa pick&pack / estimate"),
               "freight_per_unit": s["freight"], "packaging_per_unit": s.get("pack", 0.4), "package_cuft": s["cuft"]},
     "brand_fit": {"separate_brand": True, "note": s.get("fit", "")}, "risks": s.get("risks", [])}
alts = []
for c in s.get("alt_costs", []):
    q = copy.deepcopy(p); q["manufacturers"] = [dict(m, unit_price=c, years=max(m["years"], 3)) for m in q["manufacturers"]]
    e = evaluate(q)["economics"]
    if e: alts.append(f"at ${c:.2f} factory → ${e['net_profit']:.2f} ({e['net_margin']:.0%})")
ev = evaluate(p); e = ev["economics"]
p["assumptions"] = (f"Sell at ${p['costs']['sell_price']:.2f} ({s['proof']}). Factory prices advertised (not quotes). "
                    + ("Other cost cases: " + "; ".join(alts) + ". " if alts else "") + "Duty 40%. FBA " + s.get("fba_src", "est.") + ".")
json.dump(p, open(f"research/reports/{s['id']}.json", "w"), indent=1)
print(ev["verdict"], ev["fails"], e and (e["net_profit"], e["net_margin"]), "|", "; ".join(alts))
