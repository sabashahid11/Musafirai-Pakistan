"""Personalised, explainable destination recommender.

Approach: **weighted content-based matching**. Every destination is described by features
(environment tags, activities, cost, season, accessibility, popularity, suitable travel
groups ...). A traveller's preferences are scored against each destination on eight
components, each in [0, 1]; the final match score is their weighted average. Components the
user left unspecified (e.g. no month chosen) are dropped and the remaining weights are
re-normalised, so "no preference" never hurts or helps a destination.

Why not a black box? With ~50 curated destinations and no historical user ratings, a
collaborative-filtering or deep model would have nothing to learn from. A transparent scorer
is easier to defend in a data-science course, easy to tune, and can say *why* it matched.

A second, independent tool - ``similar_destinations`` - uses cosine similarity over a
numeric feature matrix ("more places like this one, but less crowded").
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config as C
from .budget import estimate_budget, pick_activities
from .formatting import fmt_pkr

GROUP_PHRASE = {
    "Students": "students", "Families": "families", "Couples": "couples",
    "Friends": "groups of friends", "Solo": "solo travellers",
}


@dataclass
class Preferences:
    environments: list[str] = field(default_factory=list)
    activities: list[str] = field(default_factory=list)
    budget_pp: float = 40000          # whole-trip budget per person, PKR, excluding travel to the destination
    days: int = 4
    travellers: int = 2
    month: str | None = None          # "Jan".."Dec" or None for "flexible"
    traveller_type: str = "Friends"
    tier: str = "Standard"
    discovery: float = 0.5            # 0 = well-known highlights, 1 = hidden gems
    access_tolerance: int = 1         # 0 easy only, 1 some rough roads, 2 anything
    weights: dict | None = None

    def to_dict(self) -> dict:
        return dict(self.__dict__)


def _join(items: list[str]) -> str:
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


# ------------------------------------------------------------------------------ components
def _env(row, p: Preferences):
    if not p.environments:
        return None
    sel = set(p.environments)
    coverage = len(sel & set(row["env_tags"])) / len(sel)
    primary = 1.0 if row["environment"] in sel else 0.0
    hits = [e for e in p.environments if e in row["env_tags"]]
    return (0.75 * coverage + 0.25 * primary,
            f"Matches your interest in {_join([h.lower() for h in hits])}" if hits else None,
            None if hits else f"Not really a {_join([e.lower() for e in p.environments])} destination")


def _acts(row, p: Preferences):
    if not p.activities:
        return None
    hits = [a for a in p.activities if a in row["activities"]]
    missing = [a for a in p.activities if a not in row["activities"]]
    score = len(hits) / len(p.activities)
    reason = f"Great for {_join([h.lower() for h in hits])}" if hits else None
    if not hits:
        caveat = "Few of your chosen activities are available here"
    elif missing:
        caveat = f"Limited options for {_join([m.lower() for m in missing])}"
    else:
        caveat = None
    return score, reason, caveat


def _budget(row, p: Preferences, costs: pd.DataFrame | None):
    chosen = pick_activities(list(row["activities"]), p.activities)
    est = estimate_budget(row, p.travellers, p.days, p.tier, chosen, costs)
    cost = est.per_person_mid
    ratio = cost / max(p.budget_pp, 1)
    if ratio <= 1:
        return 1.0, f"Estimated {fmt_pkr(cost)} per person, within your {fmt_pkr(p.budget_pp)} budget", None, cost
    # Smooth decay: ~0.9 at 10% over, 0.5 at 30% over, 0.2 at 60% over. Never exactly zero, so a
    # cheaper option still beats a pricier one even when *everything* is over budget.
    score = 1 / (1 + ((ratio - 1) / 0.3) ** 2)
    over = int(round((ratio - 1) * 100))
    how = "just over budget" if over < 2 else f"about {over}% over budget"
    return score, None, f"Estimated {fmt_pkr(cost)} per person, {how}", cost


def _season(row, p: Preferences):
    if not p.month:
        return None
    if p.month in row["poor_months"]:
        return 0.0, None, f"{p.month} is usually a difficult or closed season here"
    if p.month in row["best_months"]:
        return 1.0, f"{p.month} is one of the best months to visit", None
    return 0.6, None, None


def _duration(row, p: Preferences):
    lo, ideal, d = int(row["min_days"]), int(row["ideal_days"]), int(p.days)
    if d < lo:
        return max(0.0, 0.5 - 0.25 * (lo - d)), None, f"Needs at least {lo} day(s); you have {d}"
    if d >= ideal + 3:
        return 0.85, None, f"{ideal} day(s) is usually enough; consider pairing it with a nearby stop"
    if d >= ideal:
        return 1.0, f"{d} days fits well (about {ideal} recommended)", None
    span = max(ideal - lo, 1)
    return 0.7 + 0.3 * (d - lo) / span, None, None


def _traveller(row, p: Preferences):
    phrase = GROUP_PHRASE.get(p.traveller_type, p.traveller_type.lower())
    if p.traveller_type in row["suits"]:
        return 1.0, f"Well suited to {phrase}", None
    return 0.4, None, f"Less suited to {phrase}"


def _discovery(row, p: Preferences):
    offbeat = float(row["offbeat_score"])
    score = 1 - abs(p.discovery - offbeat)
    reason = caveat = None
    if p.discovery >= 0.65 and offbeat >= 0.5:
        reason = "Off the beaten path, away from the usual crowds"
    elif p.discovery <= 0.35 and row["popularity"] >= 4:
        reason = "A well-loved classic"
    if p.discovery >= 0.65 and row["popularity"] >= 4:
        caveat = "Very popular, so expect crowds"
    return score, reason, caveat


def _access(row, p: Preferences):
    level, tol = int(row["accessibility_level"]), int(p.access_tolerance)
    if level <= tol:
        return 1.0, ("Easy to reach" if level == 0 else None), None
    return max(0.0, 1 - 0.5 * (level - tol)), None, f"{row['accessibility']} access: more demanding than you'd like"


# ------------------------------------------------------------------------------ ranking
def score_destination(row, p: Preferences, costs: pd.DataFrame | None = None) -> dict:
    """Score a single destination. Returns score (0-100), per-component scores, reasons, caveats."""
    parts: dict[str, float] = {}
    reasons: list[str] = []
    caveats: list[str] = []
    est_cost = None

    def take(name, result):
        if result is None:
            return
        score, reason, caveat = result[:3]
        parts[name] = float(score)
        if reason:
            reasons.append(reason)
        if caveat:
            caveats.append(caveat)

    take("environment", _env(row, p))
    take("activities", _acts(row, p))
    b = _budget(row, p, costs)
    take("budget", b)
    est_cost = b[3]
    take("season", _season(row, p))
    take("duration", _duration(row, p))
    take("traveller", _traveller(row, p))
    take("discovery", _discovery(row, p))
    take("access", _access(row, p))

    weights = {**C.DEFAULT_WEIGHTS, **(p.weights or {})}
    active = {k: max(float(weights.get(k, 0)), 0.0) for k in parts}
    total_w = sum(active.values()) or 1.0
    final = sum(parts[k] * active[k] for k in parts) / total_w
    return {"score": round(100 * final, 1), "components": parts, "reasons": reasons,
            "caveats": caveats, "est_cost_pp": est_cost}


def rank_destinations(df: pd.DataFrame, p: Preferences, costs: pd.DataFrame | None = None,
                      exclude_poor_season: bool = False, strict_budget: bool = False) -> pd.DataFrame:
    """Rank destinations for the given preferences (best first)."""
    rows = []
    for _, row in df.iterrows():
        if exclude_poor_season and p.month and p.month in row["poor_months"]:
            continue
        res = score_destination(row, p, costs)
        if strict_budget and res["est_cost_pp"] > 1.25 * p.budget_pp:
            continue
        rows.append({**row.to_dict(), **res})
    if not rows:
        return pd.DataFrame(columns=list(df.columns) + ["score", "components", "reasons", "caveats", "est_cost_pp"])
    out = pd.DataFrame(rows)
    tie = "offbeat_score" if p.discovery >= 0.5 else "popularity"
    out = out.sort_values(["score", tie], ascending=[False, False]).reset_index(drop=True)
    out["rank"] = out.index + 1
    return out


# ------------------------------------------------------------------------------ similarity
def feature_matrix(df: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    """Numeric feature matrix used for cosine similarity (rows follow ``df`` order)."""
    cols: list[np.ndarray] = []
    names: list[str] = []
    for e in C.ENVIRONMENTS:
        cols.append(df["env_tags"].map(lambda t, e=e: float(e in t)).to_numpy()); names.append(f"env:{e}")
    for a in C.ACTIVITIES:
        cols.append(df["activities"].map(lambda t, a=a: float(a in t)).to_numpy()); names.append(f"act:{a}")
    for s in C.TRAVELLER_TYPES:
        cols.append(0.5 * df["suits"].map(lambda t, s=s: float(s in t)).to_numpy()); names.append(f"suits:{s}")

    def minmax(x):
        x = x.astype(float)
        return (x - x.min()) / ((x.max() - x.min()) or 1.0)

    cols.append(0.5 * df["accessibility_level"].to_numpy() / 2.0); names.append("access")
    cols.append(0.5 * minmax(df["daily_cost_pp"].to_numpy())); names.append("cost")
    cols.append(0.5 * minmax(df["elevation_m"].to_numpy())); names.append("elevation")
    cols.append(0.5 * minmax(df["popularity"].to_numpy())); names.append("popularity")
    for mth in C.MONTHS:
        cols.append(0.25 * df["best_months"].map(lambda t, mth=mth: float(mth in t)).to_numpy()); names.append(f"season:{mth}")
    return np.column_stack(cols), names


def similar_destinations(df: pd.DataFrame, name: str, k: int = 5, prefer_offbeat: bool = False) -> pd.DataFrame:
    """Top-k destinations most similar to ``name`` (cosine similarity on ``feature_matrix``).

    With ``prefer_offbeat=True`` the similarity is nudged towards less-visited places, which
    answers "I loved X - what else is like it, but quieter?".
    """
    matches = df.index[df["name"] == name]
    if len(matches) == 0:
        raise KeyError(f"Unknown destination: {name}")
    X, _ = feature_matrix(df)
    norms = np.linalg.norm(X, axis=1)
    norms[norms == 0] = 1.0
    Xn = X / norms[:, None]
    i = df.index.get_loc(matches[0])
    sim = Xn @ Xn[i]
    if prefer_offbeat:
        sim = sim * (0.75 + 0.25 * df["offbeat_score"].to_numpy())
    order = [j for j in np.argsort(-sim) if j != i][:k]
    out = df.iloc[order].copy()
    out["similarity"] = np.round(sim[order], 3)
    return out
