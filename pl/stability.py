"""Price / rank / seller-count stability checks on Keepa-style history.

Each series is a list of (iso_date, value) pairs, oldest first. Dates can be
daily or sparse; the checks use windows by date, so gaps are fine.
"""
from __future__ import annotations
from datetime import date, timedelta
from statistics import median
from . import config as C


def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


def _window(series, days: int, end: date | None = None):
    if not series:
        return []
    end = end or _d(series[-1][0])
    start = end - timedelta(days=days)
    return [v for t, v in series if start <= _d(t) <= end and v is not None]


def max_change_within(series, window_days: int = 30) -> float:
    """Largest relative swing (max/min - 1) inside any rolling window."""
    pts = [(_d(t), v) for t, v in series if v]
    worst = 0.0
    j = 0
    for i in range(len(pts)):
        while pts[i][0] - pts[j][0] > timedelta(days=window_days):
            j += 1
        vals = [v for _, v in pts[j:i + 1]]
        lo, hi = min(vals), max(vals)
        if lo > 0:
            worst = max(worst, hi / lo - 1)
    return round(worst, 3)


def check(price: list, bsr: list | None = None, sellers: list | None = None,
          monthly_units: dict | None = None) -> dict:
    """Return metrics + list of red flags. Empty flags = stable."""
    flags, m = [], {}
    if len(price) < 2:
        return {"metrics": m, "flags": ["No price history — cannot judge stability"], "stable": False}

    cur = price[-1][1]
    med90 = median(_window(price, 90))
    med365 = median(_window(price, 365))
    swing = max_change_within(_window_pairs(price, 365), 30)
    m.update(price_now=cur, price_median_90d=round(med90, 2), price_median_365d=round(med365, 2),
             price_max_30d_swing=swing)
    if abs(cur / med365 - 1) > C.MAX_CURRENT_VS_MEDIAN:
        flags.append(f"Price now ${cur:.2f} is {cur / med365 - 1:+.0%} vs 12-mo median ${med365:.2f} — use median, not today's price")
    if swing > C.MAX_PRICE_CHANGE_30D:
        flags.append(f"Price swung {swing:.0%} within 30 days — possible pump/dump or price war")

    if bsr and len(bsr) > 2:
        b30 = _window(bsr, 30)
        b90 = median(_window(bsr, 90))
        best30 = min(b30) if b30 else b90
        ratio = b90 / best30 if best30 else 1
        m.update(bsr_median_90d=int(b90), bsr_best_30d=int(best30), bsr_spike_ratio=round(ratio, 2))
        if ratio > C.MAX_BSR_SPIKE_RATIO:
            flags.append(f"Rank spiked {ratio:.1f}x better than normal recently — short-lived, don't size on it")

    if sellers and len(sellers) > 2:
        s_now = sellers[-1][1]
        s_90 = _window(sellers, 90)
        s_old = s_90[0] if s_90 else s_now
        growth = (s_now / s_old - 1) if s_old else 0
        m.update(sellers_now=s_now, sellers_90d_ago=s_old, seller_growth_90d=round(growth, 2))
        if growth > C.MAX_SELLER_GROWTH_90D:
            flags.append(f"Sellers/listings up {growth:.0%} in 90 days — saturation, price war likely")

    if monthly_units:
        vals = [v for v in monthly_units.values() if v]
        if len(vals) >= 6:
            ratio = max(vals) / max(min(vals), 1)
            m["seasonality_ratio"] = round(ratio, 2)
            if ratio > C.MAX_SEASONALITY_RATIO:
                flags.append(f"Seasonal: best month sells {ratio:.1f}x the worst — time the order")

    return {"metrics": m, "flags": flags, "stable": not flags}


def check_summary(s: dict) -> dict:
    """Keepa free-tier stats: {now, avg90, avg180, low_365, high_365, drops_per_month}."""
    flags, m = [], {}
    now, a90, a180 = s.get("now"), s.get("avg90"), s.get("avg180")
    if not (now and a90 and a180):
        return {"metrics": m, "flags": ["No Keepa price stats"], "stable": False}
    m.update(price_now=now, price_median_90d=a90, price_median_365d=a180,
             price_max_30d_swing=round(max(abs(now / a90 - 1), abs(a90 / a180 - 1)), 3))
    if abs(now / a180 - 1) > C.MAX_CURRENT_VS_MEDIAN:
        flags.append(f"Price now ${now:.2f} is {now / a180 - 1:+.0%} vs 180-day average ${a180:.2f}")
    if abs(a90 / a180 - 1) > C.MAX_PRICE_CHANGE_30D:
        flags.append(f"90-day avg moved {a90 / a180 - 1:+.0%} vs 180-day — unstable pricing")
    if (s.get("drops_per_month") or 0) > 4:
        flags.append(f"{s['drops_per_month']} price drops/month — price war")
    return {"metrics": m, "flags": flags, "stable": not flags}


def _window_pairs(series, days):
    end = _d(series[-1][0])
    start = end - timedelta(days=days)
    return [(t, v) for t, v in series if start <= _d(t) <= end]
