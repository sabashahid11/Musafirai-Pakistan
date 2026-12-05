import streamlit as st

from src import config as C
from src.budget import compare_tiers, estimate_budget, pick_activities
from src.charts import fig_budget_breakdown
from src.formatting import fmt_pkr
from src.ui import disclaimer, get_activity_costs, get_destinations, get_profile, page_header, pick_destination

page_header("Budget Estimator", "A transparent, approximate cost range for your group.", "💰")
df, costs, profile = get_destinations(), get_activity_costs(), get_profile()

dest_name = pick_destination("Destination", df["name"].tolist())
dest = df[df["name"] == dest_name].iloc[0]

c1, c2, c3 = st.columns(3)
travellers = c1.number_input("Travellers", 1, 30, int(profile["travellers"]))
days = c2.slider("Days", 1, 14, int(profile["days"]))
tier = c3.radio("Comfort level", C.COMFORT_TIERS, index=C.COMFORT_TIERS.index(profile["tier"]), horizontal=True)
default_acts = pick_activities(list(dest["activities"]), profile["activities"])
acts = st.multiselect("Planned activities (priced separately)", list(dest["activities"]), default=default_acts)
buffer_on = st.checkbox("Add a 10% contingency buffer", value=True)

est = estimate_budget(dest, int(travellers), int(days), tier, acts, costs, 0.10 if buffer_on else 0.0)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Group total (typical)", fmt_pkr(est.total_mid))
m2.metric("Per person", fmt_pkr(est.per_person_mid))
m3.metric("Per person per day", fmt_pkr(est.per_person_mid / est.days))
m4.metric("Likely range (group)", f"{est.total_low / 1000:,.0f}k to {est.total_high / 1000:,.0f}k")

if profile.get("budget_pp"):
    gap = profile["budget_pp"] - est.per_person_mid
    st.caption(("✅ Within" if gap >= 0 else "⚠️ Over") +
               f" your stated budget of {fmt_pkr(profile['budget_pp'])} per person by {fmt_pkr(abs(gap))}.")

left, right = st.columns([3, 2])
with left:
    frame = est.to_frame()
    shown = frame.rename(columns={"category": "Item", "detail": "Basis", "low": "Low", "mid": "Typical", "high": "High"})
    for col in ["Low", "Typical", "High"]:
        shown[col] = shown[col].map("{:,.0f}".format)
    st.dataframe(shown, hide_index=True)
with right:
    st.plotly_chart(fig_budget_breakdown(frame), key="budget_breakdown")
if est.skipped_activities:
    st.caption("Skipped (not offered here): " + ", ".join(est.skipped_activities))

st.markdown("##### Comfort levels side by side")
tiers = compare_tiers(dest, int(travellers), int(days), acts, costs)
for col in tiers.columns[1:]:
    tiers[col] = tiers[col].map("{:,.0f}".format)
st.dataframe(tiers, hide_index=True)
disclaimer("cost")
