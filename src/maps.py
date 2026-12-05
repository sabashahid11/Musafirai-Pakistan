"""Interactive map (Folium + OpenStreetMap tiles)."""
from __future__ import annotations

import html

import pandas as pd

from . import config as C


def _popup(row) -> str:
    esc = html.escape
    return (
        f"<div style='font-family:sans-serif;width:230px'>"
        f"<b>{esc(str(row['name']))}</b><br>"
        f"<span style='color:#555'>{esc(str(row['province']))} &middot; {esc(str(row['environment']))}</span><br>"
        f"<small>{esc(str(row['description']))}</small><br><br>"
        f"<b>Best months:</b> {esc(', '.join(row['best_months']) or 'year-round')}<br>"
        f"<b>Access:</b> {esc(str(row['accessibility']))} &middot; <b>Typical cost:</b> PKR {int(row['daily_cost_pp']):,}/person/day"
        f"</div>"
    )


def build_map(df: pd.DataFrame, focus: str | None = None, extra_places: list[dict] | None = None):
    """Return a ``folium.Map`` with one coloured marker per destination.

    ``focus`` highlights and zooms to one destination; ``extra_places`` (e.g. from OpenTripMap)
    are drawn as small grey markers around it.
    """
    import folium  # imported lazily so the rest of the package works without folium installed

    if df.empty:
        return folium.Map(location=[30.4, 69.3], zoom_start=5, tiles="OpenStreetMap")
    focus_row = df.loc[df["name"] == focus].iloc[0] if focus and (df["name"] == focus).any() else None
    if focus_row is not None:
        m = folium.Map(location=[focus_row["lat"], focus_row["lon"]], zoom_start=9,
                       tiles="OpenStreetMap", control_scale=True)
    else:
        m = folium.Map(location=[30.4, 69.3], zoom_start=5, tiles="OpenStreetMap", control_scale=True)

    for _, row in df.iterrows():
        is_focus = focus == row["name"]
        color = C.ENV_COLORS.get(row["environment"], "#555555")
        folium.CircleMarker(
            location=[row["lat"], row["lon"]], radius=11 if is_focus else 7,
            color="#111111" if is_focus else color, weight=3 if is_focus else 1,
            fill=True, fill_color=color, fill_opacity=0.9,
            tooltip=str(row["name"]), popup=folium.Popup(_popup(row), max_width=270),
        ).add_to(m)

    for place in extra_places or []:
        folium.CircleMarker(
            location=[place["lat"], place["lon"]], radius=4, color="#666666", weight=1,
            fill=True, fill_color="#bbbbbb", fill_opacity=0.9,
            tooltip=f"{place['name']} ({place['kinds'] or 'attraction'})",
        ).add_to(m)

    if focus_row is None:
        m.fit_bounds([[df["lat"].min() - 0.5, df["lon"].min() - 0.5], [df["lat"].max() + 0.5, df["lon"].max() + 0.5]])

    legend = "".join(
        f"<div><span style='display:inline-block;width:11px;height:11px;border-radius:50%;"
        f"background:{c};margin-right:6px'></span>{html.escape(e)}</div>"
        for e, c in C.ENV_COLORS.items() if e in set(df["environment"])
    )
    m.get_root().html.add_child(folium.Element(
        "<div style='position:fixed;bottom:24px;left:12px;z-index:9999;background:white;padding:8px 10px;"
        f"border:1px solid #bbb;border-radius:6px;font:12px sans-serif'><b>Environment</b>{legend}</div>"))
    return m


def map_html(m) -> str:
    """Standalone HTML for embedding with ``streamlit.components.v1.html``."""
    return m.get_root().render()
