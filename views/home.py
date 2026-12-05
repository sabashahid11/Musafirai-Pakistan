import streamlit as st

from src import config as C
from src.ui import PAGES, disclaimer, get_destinations

df = get_destinations()

st.title("🧭 MusafirAI Pakistan")
st.subheader("Trip ideas shaped around *you*, not a one-size-fits-all travel guide")
st.write(
    "Tell MusafirAI who is travelling, when, with what budget and what you love doing. "
    "It ranks Pakistani destinations (from famous valleys to lesser-known gems) and explains "
    "*why* each one fits, then helps you plan the itinerary, budget and weather."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Destinations", len(df))
c2.metric("Provinces & regions", df["province"].nunique())
c3.metric("Hidden gems", int((df["popularity"] <= 2).sum()), help="Destinations with a popularity score of 1 or 2 (out of 5).")
c4.metric("Landscapes", df["environment"].nunique())

st.divider()
st.markdown("### Why not just use Google, Pinterest or a travel blog?")
a, b, c = st.columns(3)
a.markdown("**Built only for Pakistan**  \nSeasons, road access, regional costs and local context are modelled for Pakistani travel, "
           "including places global apps barely cover.")
b.markdown("**Personalised, with reasons**  \nEvery suggestion shows a match score and plain-language reasons and caveats "
           "(over budget, wrong season, hard to reach).")
c.markdown("**From idea to plan**  \nOne tool for discovery, itinerary, budget, live weather and a map, "
           "so you do not juggle five tabs.")

st.divider()
st.markdown("### Start here")
col1, col2 = st.columns(2)
with col1:
    st.page_link(PAGES["suggestions"], label="**Personalised suggestions**: answer a few questions", icon="🎯")
    st.page_link(PAGES["explorer"], label="**Destination explorer**: browse and filter", icon="🔎")
    st.page_link(PAGES["itinerary"], label="**AI itinerary**: a day-by-day plan", icon="🗓️")
    st.page_link(PAGES["budget"], label="**Budget estimator**: approximate trip cost", icon="💰")
with col2:
    st.page_link(PAGES["weather"], label="**Weather**: live forecast per destination", icon="⛅")
    st.page_link(PAGES["map"], label="**Interactive map**: see where things are", icon="🗺️")
    st.page_link(PAGES["compare"], label="**Compare**: put destinations side by side", icon="⚖️")
    st.page_link(PAGES["insights"], label="**Data insights**: charts behind the tool", icon="📊")

st.divider()
disclaimer("safety")
disclaimer("cost")
