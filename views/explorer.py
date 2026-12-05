import streamlit as st

from src import config as C
from src.ui import destination_card, get_destinations, page_header

page_header("Destination Explorer", "Browse and filter every destination in the dataset.", "🔎")
df = get_destinations()

with st.expander("Filters", expanded=True):
    query = st.text_input("Search", placeholder="e.g. lake, fort, Skardu, camping")
    c1, c2, c3 = st.columns(3)
    provinces = c1.multiselect("Province / region", C.PROVINCES)
    envs = c2.multiselect("Landscape", C.ENVIRONMENTS)
    acts = c3.multiselect("Activities (any of)", C.ACTIVITIES)
    c4, c5, c6 = st.columns(3)
    budgets = c4.multiselect("Budget category", C.BUDGET_CATEGORIES,
                             help="Relative to other destinations, based on typical daily cost per person.")
    access = c5.multiselect("Access difficulty", C.ACCESSIBILITY)
    month = c6.selectbox("Good to visit in", ["Any month"] + C.MONTHS)
    gems_only = st.toggle("Hidden gems only (popularity 1 to 2)")

sort = st.selectbox("Sort by", ["Name (A–Z)", "Cheapest first", "Most off the beaten path", "Easiest access", "Longest season"])

mask = df["search_text"].str.contains(query.strip().lower(), regex=False) if query.strip() else df["id"].notna()
if provinces:
    mask &= df["province"].isin(provinces)
if envs:
    mask &= df["env_tags"].map(lambda t: any(e in t for e in envs))
if acts:
    mask &= df["activities"].map(lambda t: any(a in t for a in acts))
if budgets:
    mask &= df["budget_category"].isin(budgets)
if access:
    mask &= df["accessibility"].isin(access)
if month != "Any month":
    mask &= df["best_months"].map(lambda b: month in b)
if gems_only:
    mask &= df["popularity"] <= 2

res = df[mask].copy()
order = {"Name (A–Z)": ("name", True), "Cheapest first": ("daily_cost_pp", True),
         "Most off the beaten path": ("offbeat_score", False), "Easiest access": ("accessibility_level", True),
         "Longest season": ("n_best_months", False)}[sort]
res = res.sort_values(order[0], ascending=order[1]).reset_index(drop=True)

st.markdown(f"**{len(res)}** destination(s) match.")
if res.empty:
    st.info("Nothing matches those filters. Try removing one or two.")
else:
    limit = st.session_state.get("explorer_limit", 10)
    shown = res.head(limit)
    left, right = st.columns(2)
    for i, (_, row) in enumerate(shown.iterrows()):
        with (left if i % 2 == 0 else right):
            destination_card(row, key=f"exp_{row['id']}")
    if len(res) > limit:
        if st.button(f"Show more ({len(res) - limit} remaining)"):
            st.session_state["explorer_limit"] = limit + 10
            st.rerun()
