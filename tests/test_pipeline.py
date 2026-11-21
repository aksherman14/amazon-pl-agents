import json, copy
from pathlib import Path
from pl.gates import evaluate
from pl.stability import check, max_change_within
from pl.telegram import format_product

P = json.loads((Path(__file__).parent.parent / "schema.example.json").read_text())

def test_sample_is_go():
    ev = evaluate(P)
    assert ev["gates_pass"], ev["fails"]
    assert len(ev["manufacturers_ok"]) == 2          # trader dropped
    assert ev["first_order"]["units"] == 1050 or ev["first_order"]["units"] == 1000

def test_price_pump_is_rejected():
    p = copy.deepcopy(P)
    pr = p["history"]["price"]
    for i in range(len(pr) - 4, len(pr)):            # last ~20 days pumped +40%
        pr[i][1] = 42.0
    ev = evaluate(p)
    assert ev["verdict"] == "REJECT"
    assert any("swung" in f or "median" in f for f in ev["fails"])

def test_restricted_is_rejected():  # explicit False blocks
    p = copy.deepcopy(P); p["restrictions"]["can_list"] = False
    assert evaluate(p)["verdict"] == "REJECT"

def test_one_manufacturer_is_rejected():
    p = copy.deepcopy(P); p["manufacturers"] = p["manufacturers"][:1]
    assert evaluate(p)["verdict"] == "REJECT"

def test_bsr_spike_flagged():
    bsr = [["2026-%02d-01" % m, 5000] for m in range(1, 11)] + [["2026-11-10", 900]]
    price = [["2026-%02d-01" % m, 30] for m in range(1, 12)]
    assert any("Rank spiked" in f for f in check(price, bsr)["flags"])

def test_swing():
    s = [["2026-01-01", 20], ["2026-01-10", 30], ["2026-03-01", 20]]
    assert max_change_within(s, 30) == 0.5

def test_message_fits_telegram():
    ev = evaluate(P)
    msgs = format_product(P, ev)
    assert all(len(m) <= 4096 for m in msgs)

def test_keepa_summary_path():
    p = copy.deepcopy(P); p["history"] = {}
    for t in p["amazon"]["top_listings"]:
        t["keepa"] = {"now": 29.99, "avg90": 29.5, "avg180": 29.8, "drops_per_month": 0.7}
    ev = evaluate(p)
    assert ev["gates_pass"], ev["fails"]
    assert any("not checked" in w or "not done" in w for w in ev["warnings"])
    p["amazon"]["top_listings"][0]["keepa"]["now"] = 39.99   # pumped
    assert evaluate(p)["verdict"] == "REJECT"

def test_fba_estimate_uses_dim_weight():
    from pl.calc import fba_fee_estimate
    light_bulky = fba_fee_estimate(13, 6, 5.5, 0.6)   # cable box: dim weight wins
    assert light_bulky["tier"] == "large standard" and light_bulky["billable_lb"] > 3
    tiny = fba_fee_estimate(6, 4, 0.5, 0.2)
    assert tiny["tier"] == "small standard" and tiny["fee"] < 4


def test_repeat_and_family():
    from pl.registry import find_repeat, brand_family
    a = {"id": "x", "name": "Hernia belt", "category": "Health › Hip & Waist Supports",
         "amazon": {"top_listings": [{"asin": "A1"}, {"asin": "A2"}, {"asin": "A3"}]}}
    b = {"id": "y", "name": "Other", "amazon": {"top_listings": [{"asin": "A2"}, {"asin": "A3"}]}}
    c = {"id": "z", "name": "Golf holder", "amazon": {"top_listings": [{"asin": "A3"}, {"asin": "Z9"}]}}
    assert find_repeat(b, [a]) and not find_repeat(c, [a])
    assert find_repeat({**a, "resend": True}, [a]) is None
    assert brand_family(a)["key"] == "orthopedic-support" and brand_family(c) is None


def test_final_verdicts():
    import json, copy
    from pl.gates import evaluate
    p = json.loads(open("schema.example.json").read())
    ev = evaluate(p)
    assert ev["verdict"] in ("WATCH", "REQUEST SAMPLES")  # no launch dates → never silently passes
    if not any(t.get("listed_since") for t in p["amazon"]["top_listings"]):
        assert ev["verdict"] == "WATCH" and ev["newcomers"]["status"] == "unknown"
    bad = copy.deepcopy(p); bad["compliance"]["halal_ok"] = False
    assert evaluate(bad)["verdict"] == "REJECT"
    assert ev["stress"]["rows"]["all"]["margin"] < ev["economics"]["net_margin"]


def test_wholesale():
    from pl.wholesale import evaluate_wholesale
    p = {"track": "wholesale", "name": "Regular mouth canning lids 24-pack", "brand": "ExampleBrand",
         "category": "Home & Kitchen › Canning", "listing": {"asin": "B0X", "buybox_avg90": 19.99, "fba_fee": 4.2,
         "monthly_units": 1500, "fba_sellers": 6, "amazon_buybox_share": 0.1, "price_swing_90d": 0.05},
         "access": {"brand": "ungated", "category": "ungated"}, "supplier": {"name": "Dist", "unit_price": 8.0}}
    ev = evaluate_wholesale(p)
    assert ev["verdict"] == "CONTACT SUPPLIER", ev
    assert 0 < ev["max_buy"]["max_buy"] < 19.99
    p["listing"]["fba_sellers"] = 1
    assert evaluate_wholesale(p)["verdict"] == "REJECT"
    p["listing"]["fba_sellers"] = 6; p["access"] = {}
    assert evaluate_wholesale(p)["verdict"] == "WATCH"


def test_wholesale_food():
    from pl.wholesale import evaluate_wholesale
    base = {"track": "wholesale", "brand": "B", "listing": {"buybox_avg90": 24.99, "fba_fee": 5, "monthly_units": 900,
            "fba_sellers": 5, "amazon_buybox_share": 0, "price_swing_90d": 0.05},
            "access": {"brand": "ungated", "category": "ungated"}}
    ok = {**base, "name": "Raw honey 2 lb", "category": "Grocery & Gourmet Food › Honey",
          "compliance": {"halal_ok": True, "shelf_life_days": 700}}
    assert evaluate_wholesale(ok)["verdict"] == "CONTACT SUPPLIER"
    assert evaluate_wholesale({**ok, "name": "Gummy bears (gelatin)"})["verdict"] == "REJECT"
    assert evaluate_wholesale({**base, "name": "Sparkling water 24pk", "category": "Grocery › Beverages"})["verdict"] == "REJECT"
    assert evaluate_wholesale({**ok, "compliance": {}})["verdict"] == "WATCH"


def test_coverage_and_screen(tmp_path):
    from pl import coverage as CV
    from pl.productdb import ProductDB
    from pl.screen import ingest, screen_row
    cov = CV.init_roots(CV.load(tmp_path / "c.json"))
    cid, seg = CV.next_task(cov)
    CV.checkpoint(cov, cid, seg, 0, 10)
    CV.pause_all_running(cov, "runtime")
    assert CV.next_task(cov) == (cid, seg) and cov["categories"][cid]["segments"][seg]["next_page"] == 1
    kids = CV.split_segment(cov, cid, seg)
    assert len(kids) == 5
    assert screen_row({"title": "x", "price": 25, "units": None})[0] == "needs_data"   # rank alone never passes
    assert screen_row({"title": "x", "price": 25, "units": 1200})[0] == "candidate_main"
    assert screen_row({"title": "x", "price": 25, "units": 600})[0] == "candidate_watch"
    assert screen_row({"title": "x", "price": 25, "units": 1200, "amazon_retail": True})[0] == "screened_out"
    db = ProductDB(tmp_path / "db")
    rows = [{"asin": "A1", "title": "Thing holder black", "price": 25, "units": 1200, "root": 1},
            {"asin": "A2", "parent": "P", "title": "Other", "price": 25, "units": 1200, "root": 1}]
    assert ingest(db, rows)["new"] == 2
    db.mark("A1", "sent")
    assert ingest(db, [{"asin": "A9", "title": "Thing holder white", "price": 25, "units": 1300, "root": 1}])["duplicates"] == 1
    db.save(); assert ProductDB(tmp_path / "db").stats()["total"] == 3


def test_wholesale_only_actionable_sent():
    from pl.wholesale import evaluate_wholesale, worth_sending
    p = {"track": "wholesale", "name": "Lids", "brand": "B", "category": "Home & Kitchen",
         "listing": {"buybox_avg90": 19.99, "fba_fee": 4.2, "monthly_units": 1500, "fba_sellers": 6,
                     "amazon_buybox_share": 0.1, "price_swing_90d": 0.05}, "access": {}}
    assert not worth_sending(evaluate_wholesale(p), p)[0]            # access unknown, no source
    p["suppliers"] = [{"name": "Dist", "authorised": True}]
    p["access"] = {"approval_likelihood": "high"}
    assert worth_sending(evaluate_wholesale(p), p)[0]                # likely approval + authorised source
    p["access"] = {"approval_likelihood": "medium"}
    assert not worth_sending(evaluate_wholesale(p), p)[0]


def test_stability_scope_proof_only():
    import json, copy
    from pl.gates import evaluate
    p = json.load(open("research/reports/copper-water-bottle.json"))
    ev = evaluate(p)
    assert not any("BIFFELY" in f for f in ev["fails"]) and any("BIFFELY" in w for w in ev["warnings"])
    q = copy.deepcopy(p)
    q["amazon"]["top_listings"][0]["keepa"] = {"now": 49.95, "avg90": 49.95, "avg180": 39.0, "drops_per_month": 0.2}
    assert any("LIVINGNISH" in f for f in evaluate(q)["fails"])


def test_weight_over_2lb_fails():
    import json
    from pl.gates import evaluate
    p = json.load(open("reports/sent/ironing-board-cover.json"))
    p["weight_g"] = 1200
    assert any("2 lb" in f for f in evaluate(p)["fails"])
    p["weight_g"] = 320
    assert not any("2 lb" in f for f in evaluate(p)["fails"])
