"""MusafirAI Pakistan: entry point.  Run with:  streamlit run app.py"""
import streamlit as st

st.set_page_config(page_title="MusafirAI Pakistan", page_icon="🧭", layout="wide",
                   initial_sidebar_state="expanded")

from src import config as C  # noqa: E402  (must come after set_page_config)
from src.data import ensure_database  # noqa: E402
from src.ui import PAGES  # noqa: E402

ensure_database()

navigation = st.navigation([
    st.Page(PAGES["home"], title="Home", icon="🏠", default=True),
    st.Page(PAGES["suggestions"], title="Personalised Suggestions", icon="🎯"),
    st.Page(PAGES["explorer"], title="Destination Explorer", icon="🔎"),
    st.Page(PAGES["itinerary"], title="AI Itinerary", icon="🗓️"),
    st.Page(PAGES["budget"], title="Budget Estimator", icon="💰"),
    st.Page(PAGES["weather"], title="Weather", icon="⛅"),
    st.Page(PAGES["map"], title="Interactive Map", icon="🗺️"),
    st.Page(PAGES["compare"], title="Compare", icon="⚖️"),
    st.Page(PAGES["insights"], title="Data Insights", icon="📊"),
])

with st.sidebar:
    st.divider()
    st.caption(f"**{C.APP_NAME}**  \nA data science course project.  \n"
               "Costs, seasons and scores are curated estimates. Verify locally before you travel.")

navigation.run()
