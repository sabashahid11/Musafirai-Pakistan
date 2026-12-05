import pandas as pd
import streamlit as st

from src.charts import fig_forecast
from src.formatting import months_text
from src.ui import disclaimer, get_destinations, page_header, pick_destination
from src.weather import WeatherError, fetch_forecast, heads_up

page_header("Weather", "Live daily forecast for each destination (Open-Meteo).", "⛅")
df = get_destinations()
dest_name = pick_destination("Destination", df["name"].tolist())
dest = df[df["name"] == dest_name].iloc[0]
days = st.slider("Forecast length (days)", 3, 16, 7)


@st.cache_data(ttl=1800, show_spinner=False)
def cached_forecast(lat: float, lon: float, elevation: int, n_days: int):
    return fetch_forecast(lat, lon, n_days, elevation)


try:
    with st.spinner("Fetching forecast..."):
        fc = cached_forecast(float(dest["lat"]), float(dest["lon"]), int(dest["elevation_m"]), int(days))
except WeatherError as exc:
    st.error(f"{exc} The seasonal guide below still works offline.")
    fc = None

if fc is not None and not fc.empty:
    today = fc.iloc[0]

    def num(v):
        return 0.0 if pd.isna(v) else float(v)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Today", f"{today['icon']} {today['summary']}")
    c2.metric("High / Low", f"{num(today['tmax_c']):.0f}° / {num(today['tmin_c']):.0f}°C")
    c3.metric("Rain / snow", f"{num(today['rain_mm']):.1f} mm")
    c4.metric("Max wind", f"{num(today['wind_kmh']):.0f} km/h")
    for alert in heads_up(fc):
        st.warning(alert)
    st.plotly_chart(fig_forecast(fc), key="forecast_chart")
    table = fc.assign(Date=fc["date"].dt.strftime("%a %d %b"), Weather=fc["icon"] + " " + fc["summary"])
    st.dataframe(table[["Date", "Weather", "tmax_c", "tmin_c", "rain_mm", "rain_prob_pct", "wind_kmh"]].rename(columns={
        "tmax_c": "High °C", "tmin_c": "Low °C", "rain_mm": "Rain mm", "rain_prob_pct": "Rain chance %", "wind_kmh": "Wind km/h"}),
        hide_index=True)
    st.caption("Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Mountain weather can differ from the grid-cell forecast.")

st.markdown("##### Seasonal guide (from our dataset)")
a, b = st.columns(2)
a.success(f"**Best months:** {months_text(list(dest['best_months']))}")
b.error(f"**Usually best avoided:** {months_text(list(dest['poor_months']), empty='None noted')}")
if dest["travel_note"]:
    st.info(dest["travel_note"])
disclaimer("safety")
