"""Unit economics and first-order sizing."""
from __future__ import annotations
import math
from . import config as C


def landed_cost(unit_price: float, freight_per_unit: float, duty_rate: float = 0.0,
                packaging_per_unit: float = 0.0, prep_per_unit: float = 0.0) -> float:
    """Factory price + freight to FBA + duty (on factory price) + packaging + prep."""
    return round(unit_price + freight_per_unit + unit_price * duty_rate
                 + packaging_per_unit + prep_per_unit, 2)


def unit_economics(sell_price: float, landed: float, fba_fee: float,
                   referral_fee: float = C.REFERRAL_FEE, tacos: float = C.TACOS,
                   returns: float = C.RETURNS_RESERVE, storage_per_unit: float = 0.0) -> dict:
    referral = sell_price * referral_fee
    ads = sell_price * tacos
    ret = sell_price * returns
    costs = landed + fba_fee + referral + ads + ret + storage_per_unit
    net = sell_price - costs
    return {
        "sell_price": round(sell_price, 2),
        "landed_cost": round(landed, 2),
        "fba_fee": round(fba_fee, 2),
        "referral_fee": round(referral, 2),
        "ads": round(ads, 2),
        "returns_reserve": round(ret, 2),
        "storage": round(storage_per_unit, 2),
        "net_profit": round(net, 2),
        "net_margin": round(net / sell_price, 3) if sell_price else 0.0,
        "roi": round(net / landed, 3) if landed else 0.0,
        "breakeven_price": round((landed + fba_fee + storage_per_unit)
                                 / (1 - referral_fee - tacos - returns), 2),
    }


def first_order(mid_competitor_daily_units: float, moq: int | None = None,
                days: int = C.FIRST_ORDER_DAYS, buffer: float = C.LAUNCH_BUFFER) -> dict:
    """Size the test order from a *mid-ranked* competitor's sales, not the leader's."""
    raw = mid_competitor_daily_units * days * (1 + buffer)
    qty = max(C.FIRST_ORDER_MIN, min(C.FIRST_ORDER_MAX, math.ceil(raw / 50) * 50))
    note = ""
    if moq and moq > qty:
        note = f"Factory MOQ {moq} > plan {qty}: negotiate a trial order or pick the alternative factory"
    return {"units": qty, "basis_daily_units": mid_competitor_daily_units,
            "days": days, "buffer": buffer, "note": note}


def cash_needed(units: int, landed: float, samples: float = 150.0,
                launch_ads: float | None = None, sell_price: float = 0.0,
                branding: float = 0.0) -> dict:
    stock = units * landed
    ads = launch_ads if launch_ads is not None else round(units * 0.3 * sell_price * 0.30, 2)
    total = stock + samples + ads + branding
    return {"stock": round(stock, 2), "samples": samples, "launch_ads": round(ads, 2),
            "branding_photos": branding, "total": round(total, 2)}
