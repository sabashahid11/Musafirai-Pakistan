import pandas as pd
import streamlit as st

from src.charts import fig_radar
from src.formatting import fmt_pkr, months_text
from src.recommender import similar_destinations
from src.ui import disclaimer, get_destinations, page_header

page_header("Compare Destinations", "Put 2 to 4 destinations side by side.", "⚖️")
df = get_destinations()
names = df["name"].tolist()

focus = st.session_state.get("focus_destination")
default = []
if focus in names:
    default = [focus] + similar_destinations(df, focus, k=2)["name"].tolist()
picked = st.multiselect("Choose destinations", names, default=default, max_selections=4)

if len(picked) < 2:
    st.info("Pick at least two destinations to compare.")
    st.stop()

sub = df[df["name"].isin(picked)].set_index("name").loc[picked]
table = pd.DataFrame({
    "Province / region": sub["province"],
    "Landscape": sub["env_tags"].map(", ".join),
    "Access": sub["accessibility"],
    "Typical cost / person / day": sub["daily_cost_pp"].map(fmt_pkr),
    "Budget category": sub["budget_category"],
    "Best months": sub["best_months"].map(lambda b: months_text(list(b))),
    "Usually avoid": sub["poor_months"].map(lambda b: months_text(list(b), empty="None noted")),
    "Suggested stay": sub.apply(lambda r: f"{r['min_days']} to {r['ideal_days']} days", axis=1),
    "Popularity (1 hidden to 5 busy)": sub["popularity"].astype(str),
    "Good for": sub["suits"].map(", ".join),
    "Activities": sub["activities"].map(", ".join),
}).T
st.dataframe(table)

st.plotly_chart(fig_radar(df, picked), key="compare_radar")

st.markdown("##### Quick verdicts")
st.markdown(
    f"- 💸 **Cheapest:** {sub['daily_cost_pp'].idxmin()}\n"
    f"- 🚗 **Easiest to reach:** {sub['accessibility_level'].idxmin()}\n"
    f"- 📅 **Longest season:** {sub['n_best_months'].idxmax()}\n"
    f"- 🌿 **Most off the beaten path:** {sub['offbeat_score'].idxmax()}\n"
    f"- 🎯 **Most activity variety:** {sub['n_activities'].idxmax()}")
disclaimer("cost")
