"""Rule-based trip budget estimator.

For one destination the estimate is built from transparent components:

* **Accommodation**  rooms x room rate (for the chosen comfort tier) x nights
* **Food**           per-person daily food cost x tier factor x people x days
* **Local transport** per-person daily local transport x tier factor x people x days
* **Activities**     illustrative per-person or per-vehicle/guide costs from ``activity_costs``
* **Buffer**         optional contingency percentage

Each component gets a low / mid / high value so the app can show a *range* rather than a
falsely precise number. Travel *to* the destination is intentionally excluded.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import pandas as pd

from . import config as C


@dataclass
class BudgetEstimate:
    destination: str
    travellers: int
    days: int
    nights: int
    tier: str
    lines: list[dict] = field(default_factory=list)
    skipped_activities: list[str] = field(default_factory=list)

    # ---- totals ----------------------------------------------------------------------------
    def _sum(self, key: str) -> int:
        return int(sum(line[key] for line in self.lines))

    @property
    def total_low(self) -> int:
        return self._sum("low")

    @property
    def total_mid(self) -> int:
        return self._sum("mid")

    @property
    def total_high(self) -> int:
        return self._sum("high")

    @property
    def per_person_mid(self) -> int:
        return int(round(self.total_mid / max(self.travellers, 1)))

    @property
    def per_day_mid(self) -> int:
        return int(round(self.total_mid / max(self.days, 1)))

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.lines, columns=["category", "detail", "low", "mid", "high"])


def pick_activities(offered: list[str], wanted: list[str], max_n: int = 3) -> list[str]:
    """Activities to price: the wanted ones the destination offers, else the first two it offers."""
    matched = [a for a in wanted if a in offered][:max_n]
    return matched or list(offered)[:2]


def _line(category: str, detail: str, base: float, low_f: float = C.COST_LOW_FACTOR,
          high_f: float = C.COST_HIGH_FACTOR) -> dict:
    return {"category": category, "detail": detail, "low": int(round(base * low_f)),
            "mid": int(round(base)), "high": int(round(base * high_f))}


def estimate_budget(dest, travellers: int, days: int, tier: str = "Standard",
                    activities: list[str] | None = None, activity_costs: pd.DataFrame | None = None,
                    buffer_pct: float = 0.0) -> BudgetEstimate:
    """Estimate the cost of a trip to ``dest`` (a row of the destinations table)."""
    if tier not in C.TIER_FACTORS:
        raise ValueError(f"tier must be one of {list(C.TIER_FACTORS)}")
    travellers, days = max(int(travellers), 1), max(int(days), 1)
    nights = max(days - 1, 0)
    room_col, food_f, transport_f = C.TIER_FACTORS[tier]
    rooms = math.ceil(travellers / C.PEOPLE_PER_ROOM)

    est = BudgetEstimate(destination=str(dest["name"]), travellers=travellers, days=days,
                         nights=nights, tier=tier)

    stay_base = rooms * float(dest[room_col]) * nights
    detail = (f"{rooms} room(s) x {nights} night(s) at about PKR {int(dest[room_col]):,}"
              if nights else "Day trip: no overnight stay")
    est.lines.append(_line("Accommodation", detail, stay_base))
    est.lines.append(_line("Food", f"{travellers} people x {days} day(s), {tier.lower()} dining",
                           travellers * days * float(dest["food_pp"]) * food_f))
    est.lines.append(_line("Local transport", f"{travellers} people x {days} day(s) (taxis, shared vans)",
                           travellers * days * float(dest["transport_pp"]) * transport_f))

    offered = list(dest["activities"])
    if activities and activity_costs is not None:
        table = activity_costs.set_index("activity")
        for name in activities:
            if name not in offered or name not in table.index:
                est.skipped_activities.append(name)
                continue
            row = table.loc[name]
            if row["unit"] == "per_group":
                groups = math.ceil(travellers / int(row["group_capacity"]))
                detail = f"{groups} guide/vehicle(s) for {travellers} people"
            else:
                groups = travellers
                detail = f"{travellers} people"
            low, high = float(row["cost_low"]) * groups, float(row["cost_high"]) * groups
            est.lines.append({"category": f"Activity: {name}", "detail": detail,
                              "low": int(round(low)), "mid": int(round((low + high) / 2)),
                              "high": int(round(high))})

    if buffer_pct > 0:
        subtotal = {k: est._sum(k) for k in ("low", "mid", "high")}
        est.lines.append({"category": "Contingency buffer", "detail": f"{buffer_pct:.0%} of the subtotal",
                          **{k: int(round(v * buffer_pct)) for k, v in subtotal.items()}})
    return est


def compare_tiers(dest, travellers: int, days: int, activities: list[str] | None,
                  activity_costs: pd.DataFrame | None) -> pd.DataFrame:
    """Per-person mid estimate (and range) for each comfort tier, for a side-by-side view."""
    rows = []
    for tier in C.COMFORT_TIERS:
        e = estimate_budget(dest, travellers, days, tier, activities, activity_costs)
        rows.append({"Tier": tier, "Low (per person)": int(round(e.total_low / e.travellers)),
                     "Typical (per person)": e.per_person_mid,
                     "High (per person)": int(round(e.total_high / e.travellers)),
                     "Group total (typical)": e.total_mid})
    return pd.DataFrame(rows)
