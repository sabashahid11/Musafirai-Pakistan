import streamlit as st
import streamlit.components.v1 as components

from src import config as C
from src.places import PlacesError, nearby_attractions
from src.ui import disclaimer, get_destinations, get_secret, page_header

page_header("Interactive Map", "Every destination on an OpenStreetMap base. Click a marker for details.", "🗺️")
df = get_destinations()

c1, c2 = st.columns(2)
envs = c1.multiselect("Landscapes", C.ENVIRONMENTS, default=C.ENVIRONMENTS)
provinces = c2.multiselect("Provinces / regions", C.PROVINCES, default=C.PROVINCES)
view = df[df["environment"].isin(envs) & df["province"].isin(provinces)].reset_index(drop=True)

focus_options = ["All destinations"] + view["name"].tolist()
last = st.session_state.get("focus_destination")
focus_choice = st.selectbox("Zoom to a destination", focus_options,
                            index=focus_options.index(last) if last in focus_options else 0)
focus = None if focus_choice == "All destinations" else focus_choice

extra = []
otm_key = get_secret("OPENTRIPMAP_API_KEY")
if focus:
    st.session_state["focus_destination"] = focus
    if otm_key and st.toggle("Show more nearby attractions (OpenTripMap)", value=True):
        row = view[view["name"] == focus].iloc[0]
        try:
            extra = nearby_attractions(float(row["lat"]), float(row["lon"]), otm_key)
        except PlacesError as exc:
            st.caption(f"Nearby attractions unavailable: {exc}")
    elif not otm_key:
        st.caption("Add an `OPENTRIPMAP_API_KEY` to also show extra nearby attractions around the selected place.")

try:
    from src.maps import build_map, map_html
    components.html(map_html(build_map(view, focus, extra)), height=640)
except ImportError:
    st.warning("Folium is not installed, showing a basic map instead. Run `pip install folium` for the full map.")
    st.map(view.rename(columns={"lon": "longitude", "lat": "latitude"})[["latitude", "longitude"]])

st.caption("Map data © OpenStreetMap contributors.")
st.dataframe(view[["name", "province", "environment", "accessibility", "budget_category"]]
             .rename(columns={"name": "Destination", "province": "Province / region", "environment": "Landscape",
                              "accessibility": "Access", "budget_category": "Budget"}), hide_index=True)
disclaimer("safety")
