import streamlit as st

from src.charts import (fig_cost_box, fig_env_distribution, fig_geo, fig_popularity_cost,
                        fig_province_distribution, fig_season_heatmap)
from src.formatting import fmt_pkr
from src.ui import get_destinations, get_meta, page_header

page_header("Data Insights", "The exploratory analysis behind the recommendations.", "📊")
df, meta = get_destinations(), get_meta()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Destinations", len(df))
c2.metric("Median daily cost / person", fmt_pkr(df["daily_cost_pp"].median()))
c3.metric("Share that are hidden gems", f"{(df['popularity'] <= 2).mean():.0%}")
c4.metric("Challenging access", f"{(df['accessibility'] == 'Challenging').mean():.0%}")

t1, t2, t3, t4, t5 = st.tabs(["Coverage", "Geography", "Costs", "Seasons", "Popularity"])
with t1:
    a, b = st.columns(2)
    a.plotly_chart(fig_env_distribution(df), key="ins_env")
    b.plotly_chart(fig_province_distribution(df), key="ins_prov")
with t2:
    st.plotly_chart(fig_geo(df), key="ins_geo")
with t3:
    st.plotly_chart(fig_cost_box(df), key="ins_cost")
    st.caption("Mid-range cost per person per day = half a standard room + food + local transport.")
with t4:
    st.plotly_chart(fig_season_heatmap(df), key="ins_season")
with t5:
    st.plotly_chart(fig_popularity_cost(df), key="ins_pop")
    st.markdown("**Hidden gems in the dataset**")
    gems = df[df["popularity"] <= 2].sort_values("daily_cost_pp")
    st.dataframe(gems[["name", "province", "environment", "accessibility", "daily_cost_pp"]].rename(columns={
        "name": "Destination", "province": "Province / region", "environment": "Landscape",
        "accessibility": "Access", "daily_cost_pp": "PKR / person / day"}), hide_index=True)

with st.expander("Data quality report (from the cleaning pipeline)"):
    rep = meta["cleaning_report"]
    st.write(f"Database built (UTC): `{meta['built_at_utc']}`")
    st.write(f"Rows in: **{rep['rows_in']}**, rows out: **{rep['rows_out']}**")
    for key in ["duplicates_removed", "rows_dropped", "unknown_labels_removed", "values_imputed",
                "month_overlaps_fixed", "day_ranges_fixed"]:
        st.write(f"- {key.replace('_', ' ').capitalize()}: {rep[key] if rep[key] else 'none'}")
st.caption("Costs, seasons and popularity scores are curated estimates, not official statistics.")
