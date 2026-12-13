"""Interactive Plotly charts for the Insights, Budget, Weather and Comparison pages.

Every function takes plain DataFrames and returns a ``plotly.graph_objects.Figure`` so the same
charts can be reused in the notebook.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import config as C

_LAYOUT = dict(margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")


def fig_env_distribution(df: pd.DataFrame) -> go.Figure:
    counts = df["environment"].value_counts().reindex(C.ENVIRONMENTS).dropna()
    fig = go.Figure(go.Bar(x=counts.index, y=counts.values, marker_color=[C.ENV_COLORS[e] for e in counts.index],
                           text=counts.values, textposition="outside"))
    fig.update_layout(title="Destinations by primary environment", yaxis_title="Destinations", **_LAYOUT)
    return fig


def fig_province_distribution(df: pd.DataFrame) -> go.Figure:
    counts = df.groupby(["province", "environment"]).size().reset_index(name="n")
    order = df["province"].value_counts().index.tolist()
    fig = px.bar(counts, x="n", y="province", color="environment", orientation="h",
                 color_discrete_map=C.ENV_COLORS, category_orders={"province": order[::-1]},
                 labels={"n": "Destinations", "province": ""})
    fig.update_layout(title="Coverage by province / region", **_LAYOUT)
    return fig


def fig_geo(df: pd.DataFrame) -> go.Figure:
    fig = px.scatter_geo(df, lat="lat", lon="lon", color="environment", size="popularity", size_max=14,
                         hover_name="name", hover_data={"province": True, "accessibility": True,
                                                         "lat": False, "lon": False, "popularity": False},
                         color_discrete_map=C.ENV_COLORS)
    fig.update_geos(fitbounds="locations", showcountries=True, countrycolor="#8a8a8a", showland=True,
                    landcolor="#f4f1e8", showocean=True, oceancolor="#e3eef6", showcoastlines=True)
    fig.update_layout(title="Where the destinations are (marker size = popularity)", height=520, **_LAYOUT)
    return fig


def fig_cost_box(df: pd.DataFrame) -> go.Figure:
    order = df.groupby("province")["daily_cost_pp"].median().sort_values().index.tolist()
    fig = px.box(df, x="province", y="daily_cost_pp", points="all", hover_name="name",
                 category_orders={"province": order}, color_discrete_sequence=["#2F6690"],
                 labels={"daily_cost_pp": "PKR per person per day", "province": ""})
    fig.update_layout(title="Typical daily cost per person by province (mid-range)", **_LAYOUT)
    return fig


def season_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """% of destinations of each environment that are in their 'best' season, by month."""
    rows = {}
    for env in C.ENVIRONMENTS:
        sub = df[df["env_tags"].map(lambda t, env=env: env in t)]
        if sub.empty:
            continue
        rows[env] = [100 * sub["best_months"].map(lambda b, m=m: m in b).mean() for m in C.MONTHS]
    return pd.DataFrame(rows, index=C.MONTHS).T


def fig_season_heatmap(df: pd.DataFrame) -> go.Figure:
    mat = season_matrix(df)
    fig = go.Figure(go.Heatmap(z=mat.values, x=mat.columns, y=mat.index, colorscale="YlGn", zmin=0, zmax=100,
                               colorbar=dict(title="% in season"),
                               hovertemplate="%{y} in %{x}: %{z:.0f}% of places in season<extra></extra>"))
    fig.update_layout(title="When is each landscape at its best?", **_LAYOUT)
    return fig


def fig_popularity_cost(df: pd.DataFrame) -> go.Figure:
    rng = np.random.default_rng(7)
    plot = df.assign(popularity_jitter=df["popularity"] + rng.uniform(-0.18, 0.18, len(df)))
    fig = px.scatter(plot, x="popularity_jitter", y="daily_cost_pp", color="accessibility", hover_name="name",
                     category_orders={"accessibility": C.ACCESSIBILITY},
                     color_discrete_map={"Easy": "#2E8B57", "Moderate": "#F2A541", "Challenging": "#C1440E"},
                     labels={"popularity_jitter": "Popularity (1 = hidden gem, 5 = very popular)",
                             "daily_cost_pp": "PKR per person per day"})
    fig.update_layout(title="Are popular places more expensive?", **_LAYOUT)
    return fig


def fig_radar(df: pd.DataFrame, names: list[str]) -> go.Figure:
    """Radar chart comparing selected destinations on five 0-1 scores (scaled across the full dataset)."""
    def minmax(s):
        return (s - s.min()) / ((s.max() - s.min()) or 1.0)

    feats = pd.DataFrame({
        "Affordability": 1 - minmax(df["daily_cost_pp"]),
        "Easy access": 1 - df["accessibility_level"] / 2,
        "Season length": df["n_best_months"] / 12,
        "Activity variety": df["n_activities"] / max(df["n_activities"].max(), 1),
        "Hidden-gem factor": df["offbeat_score"],
    }).set_axis(df["name"].to_numpy())  # positional: avoid re-indexing the Series by name (gave all-NaN)
    cats = list(feats.columns)
    fig = go.Figure()
    for n in names:
        vals = feats.loc[n, cats].tolist()
        fig.add_trace(go.Scatterpolar(r=vals + vals[:1], theta=cats + cats[:1], fill="toself", name=n, opacity=0.55))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 1], showticklabels=False)),
                      title="Destination profile (outer edge = better / more of it)", **_LAYOUT)
    return fig


def fig_budget_breakdown(frame: pd.DataFrame) -> go.Figure:
    fig = px.bar(frame, x="mid", y="category", orientation="h", text=frame["mid"].map(lambda v: f"{v:,}"),
                 labels={"mid": "PKR (typical)", "category": ""}, color_discrete_sequence=["#2E8B57"])
    fig.update_layout(title="Where the money goes", yaxis=dict(autorange="reversed"), **_LAYOUT)
    fig.update_traces(textposition="outside", cliponaxis=False)
    return fig


def fig_forecast(forecast: pd.DataFrame) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=forecast["date"], y=forecast["rain_mm"], name="Rain / snow (mm)",
                         marker_color="#9ec5e8", opacity=0.8), secondary_y=True)
    fig.add_trace(go.Scatter(x=forecast["date"], y=forecast["tmax_c"], name="High (°C)", mode="lines+markers",
                             line=dict(color="#C1440E")), secondary_y=False)
    fig.add_trace(go.Scatter(x=forecast["date"], y=forecast["tmin_c"], name="Low (°C)", mode="lines+markers",
                             line=dict(color="#2F6690")), secondary_y=False)
    fig.update_yaxes(title_text="Temperature (°C)", secondary_y=False)
    fig.update_yaxes(title_text="Precipitation (mm)", secondary_y=True, rangemode="tozero")
    fig.update_layout(title="Daily forecast", hovermode="x unified", **_LAYOUT)
    return fig
