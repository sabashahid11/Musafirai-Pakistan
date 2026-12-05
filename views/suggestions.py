import streamlit as st

from src import config as C
from src.formatting import months_text
from src.recommender import Preferences, rank_destinations, similar_destinations
from src.ui import destination_card, disclaimer, get_activity_costs, get_destinations, get_profile, page_header, set_profile

page_header("Personalised Suggestions",
            "Answer a few questions and get destinations ranked for you, with reasons.", "🎯")
df, costs = get_destinations(), get_activity_costs()
profile = get_profile()

month_options = ["Flexible"] + C.MONTHS
tolerance_labels = list(C.ACCESS_TOLERANCE)

with st.form("prefs_form"):
    st.markdown("##### Your trip")
    c1, c2, c3 = st.columns(3)
    traveller_type = c1.selectbox("Who is travelling?", C.TRAVELLER_TYPES,
                                  index=C.TRAVELLER_TYPES.index(profile["traveller_type"]))
    travellers = c2.number_input("Number of travellers", 1, 30, int(profile["travellers"]))
    days = c3.slider("Trip length (days)", 1, 14, int(profile["days"]))
    c4, c5, c6 = st.columns(3)
    month = c4.selectbox("Travel month", month_options,
                         index=month_options.index(profile["month"]) if profile["month"] in month_options else 0)
    budget_pp = c5.number_input("Budget per person (PKR, whole trip)", 5000, 1_000_000, int(profile["budget_pp"]),
                                step=5000, help="Excludes travel to the destination (flights, fuel, intercity buses).")
    tier = c6.selectbox("Comfort level", C.COMFORT_TIERS, index=C.COMFORT_TIERS.index(profile["tier"]))

    st.markdown("##### What you enjoy")
    envs = st.multiselect("Landscapes", C.ENVIRONMENTS, default=profile["environments"])
    acts = st.multiselect("Activities", C.ACTIVITIES, default=profile["activities"])
    discovery = st.slider("Well-known highlights  ↔  hidden gems", 0, 100, int(profile["discovery"] * 100),
                          help="Move right to prioritise lesser-visited places.")
    tolerance = st.select_slider("How adventurous are you about getting there?", options=tolerance_labels,
                                 value=tolerance_labels[int(profile["access_tolerance"])])

    with st.expander("Fine-tune what matters most (optional)"):
        st.caption("Raise a slider to make that factor count more in the ranking.")
        weights = {}
        cols = st.columns(2)
        for i, (k, w) in enumerate(C.DEFAULT_WEIGHTS.items()):
            weights[k] = cols[i % 2].slider(C.WEIGHT_LABELS[k], 0, 40, int(round(w * 100)), key=f"w_{k}") / 100
    o1, o2 = st.columns(2)
    exclude_poor = o1.checkbox("Hide places that are usually closed or very difficult in my month", value=True)
    strict_budget = o2.checkbox("Hide places far above my budget", value=False)
    submitted = st.form_submit_button("Find my destinations", type="primary")

if submitted:
    prefs = Preferences(environments=envs, activities=acts, budget_pp=float(budget_pp), days=int(days),
                        travellers=int(travellers), month=None if month == "Flexible" else month,
                        traveller_type=traveller_type, tier=tier, discovery=discovery / 100,
                        access_tolerance=C.ACCESS_TOLERANCE[tolerance], weights=weights)
    st.session_state["suggestion_request"] = {"prefs": prefs, "exclude_poor": exclude_poor, "strict": strict_budget}
    set_profile({"travellers": prefs.travellers, "days": prefs.days, "month": prefs.month,
                 "budget_pp": prefs.budget_pp, "tier": tier, "traveller_type": traveller_type,
                 "environments": envs, "activities": acts, "discovery": prefs.discovery,
                 "access_tolerance": prefs.access_tolerance})

req = st.session_state.get("suggestion_request")
if not req:
    st.info("Fill in the form and press **Find my destinations**. Your answers are also used as defaults on the "
            "itinerary, budget and weather pages.")
    disclaimer("safety")
    st.stop()

prefs: Preferences = req["prefs"]
ranked = rank_destinations(df, prefs, costs, exclude_poor_season=req["exclude_poor"], strict_budget=req["strict"])

st.divider()
if ranked.empty:
    st.warning("No destinations survive your filters. Try unticking the two 'hide' options or raising the budget.")
    st.stop()

n = (st.slider("How many suggestions to show?", 3, min(12, len(ranked)), min(6, len(ranked)))
     if len(ranked) > 3 else len(ranked))
top = ranked.head(n)

st.success(f"Top pick for you: **{top.iloc[0]['name']}** ({top.iloc[0]['score']:.0f}% match)")
left, right = st.columns(2)
for i, (_, row) in enumerate(top.iterrows()):
    with (left if i % 2 == 0 else right):
        destination_card(row, key=f"sug_{row['id']}", extra_lines=row["reasons"], caveats=row["caveats"],
                         match=row["score"], rank=int(row["rank"]))

with st.expander("How were these scored?"):
    st.caption("Each factor is scored 0 to 100 for that destination; the match score is their weighted average "
               "(factors you left open are ignored).")
    table = top[["name"]].rename(columns={"name": "Destination"}).copy()
    for k in C.DEFAULT_WEIGHTS:
        table[C.WEIGHT_LABELS[k]] = [round(100 * c[k]) if k in c else None for c in top["components"]]
    table["Estimated cost / person"] = top["est_cost_pp"].map(lambda v: f"PKR {int(v):,}")
    st.dataframe(table, hide_index=True)

best = top.iloc[0]["name"]
quiet = similar_destinations(df, best, k=3, prefer_offbeat=True)
st.markdown(f"##### Like {best} but want something quieter?")
st.write(" · ".join(f"**{r['name']}** ({r['similarity']:.0%} similar)" for _, r in quiet.iterrows()))

export = top.assign(
    best_months=top["best_months"].map(lambda b: months_text(list(b))),
    why=top["reasons"].map("; ".join), watch_out=top["caveats"].map("; ".join),
)[["rank", "name", "province", "environment", "score", "est_cost_pp", "best_months", "why", "watch_out"]]
st.download_button("Download my shortlist (CSV)", export.to_csv(index=False).encode("utf-8"),
                   file_name="musafirai_shortlist.csv", mime="text/csv")
disclaimer("cost")
disclaimer("safety")
