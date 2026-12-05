import time

import streamlit as st

from src import config as C
from src.budget import estimate_budget, pick_activities
from src.itinerary import PACE_PER_DAY, generate_itinerary, itinerary_to_markdown
from src.formatting import fmt_pkr
from src.ui import (disclaimer, get_activity_costs, get_destinations, get_profile, get_secret, page_header,
                    pick_destination)
from src.weather import WeatherError, fetch_forecast, summarise

page_header("AI Itinerary Generator", "A day-by-day plan grounded in our destination data, written with Google Gemini.", "🗓️")
df, costs, profile = get_destinations(), get_activity_costs(), get_profile()
names = df["name"].tolist()

dest_name = pick_destination("Destination", names)
dest = df[df["name"] == dest_name].iloc[0]

c1, c2, c3 = st.columns(3)
days = c1.slider("Days", 1, 10, min(int(profile["days"]), 10))
travellers = c2.number_input("Travellers", 1, 30, int(profile["travellers"]))
traveller_type = c3.selectbox("Travelling as", C.TRAVELLER_TYPES, index=C.TRAVELLER_TYPES.index(profile["traveller_type"]))
c4, c5, c6 = st.columns(3)
month_options = ["Flexible"] + C.MONTHS
month = c4.selectbox("Month", month_options, index=month_options.index(profile["month"]) if profile["month"] in month_options else 0)
tier = c5.selectbox("Comfort level", C.COMFORT_TIERS, index=C.COMFORT_TIERS.index(profile["tier"]))
pace = c6.selectbox("Pace", list(PACE_PER_DAY), index=1)
interests = st.multiselect("Interests for this trip", list(dest["activities"]),
                           default=[a for a in profile["activities"] if a in dest["activities"]])
notes = st.text_area("Anything else? (optional)", max_chars=300,
                     placeholder="e.g. travelling with a toddler, vegetarian, early riser, wants one rest day")
use_weather = st.toggle("Mention the live forecast in the plan", value=False,
                        help="Adds a one-line summary of the next 7 days from Open-Meteo.")

with st.expander("AI settings"):
    server_key = get_secret("GEMINI_API_KEY")
    user_key = st.text_input("Your Gemini API key (optional)", type="password",
                             help="Used only for this session. Get a free key from Google AI Studio.")
    model = get_secret("GEMINI_MODEL", C.DEFAULT_GEMINI_MODEL) or C.DEFAULT_GEMINI_MODEL
    api_key = user_key or server_key
    st.caption(f"Model: `{model}` · " + ("API key found ✅" if api_key else "No API key: a simple template plan will be used instead."))

if st.button("Generate itinerary", type="primary"):
    if time.time() - st.session_state.get("last_generation", 0) < 5:
        st.warning("Please wait a few seconds between requests.")
    else:
        st.session_state["last_generation"] = time.time()
        weather_line = None
        if use_weather:
            try:
                weather_line = summarise(fetch_forecast(dest["lat"], dest["lon"], 7, dest["elevation_m"]))
            except WeatherError:
                st.caption("Forecast unavailable, continuing without it.")
        budget_pp = profile["budget_pp"] if profile.get("budget_pp") else None
        with st.spinner("Planning your trip..."):
            result = generate_itinerary(
                dest, days, int(travellers), traveller_type, budget_pp, tier, interests,
                None if month == "Flexible" else month, pace, notes, api_key, model, weather_line)
        st.session_state["itinerary_result"] = {"dest": dest_name, "result": result, "days": days,
                                                "travellers": int(travellers), "tier": tier, "interests": interests}

saved = st.session_state.get("itinerary_result")
if saved and saved["dest"] == dest_name:
    it = saved["result"]
    st.divider()
    st.subheader(it["title"])
    if it["source"] == "gemini":
        st.caption(f"✨ Written by Gemini ({it.get('model', model)}) from our curated destination data. Always double-check details locally.")
    else:
        st.warning(f"Showing a template plan instead of an AI-written one. Reason: {it.get('fallback_reason', 'unavailable')}")
    for w in it.get("warnings", []):
        st.caption(f"ℹ️ {w}")
    if it["summary"]:
        st.write(it["summary"])
    for d in it["days"]:
        with st.expander(f"Day {d['day']}: {d['theme']}", expanded=d["day"] == 1):
            st.markdown(f"🌅 **Morning:** {d['morning']}")
            st.markdown(f"☀️ **Afternoon:** {d['afternoon']}")
            st.markdown(f"🌙 **Evening:** {d['evening']}")
            for t in d["tips"]:
                st.caption(f"💡 {t}")
    a, b = st.columns(2)
    with a:
        st.markdown("**Alternatives**")
        for x in it["alternatives"]:
            st.markdown(f"- {x}")
    with b:
        st.markdown("**Planning tips**")
        for x in it["planning_tips"]:
            st.markdown(f"- {x}")

    est = estimate_budget(dest, saved["travellers"], saved["days"], saved["tier"],
                          pick_activities(list(dest["activities"]), saved["interests"]), costs)
    st.info(f"💰 Approximate cost for this plan: **{fmt_pkr(est.per_person_mid)} per person** "
            f"({fmt_pkr(est.total_low / est.travellers)} to {fmt_pkr(est.total_high / est.travellers)}), excluding travel to the destination. "
            "See the Budget page for the breakdown.")
    st.download_button("Download itinerary (Markdown)", itinerary_to_markdown(it, dest_name).encode("utf-8"),
                       file_name=f"itinerary_{dest['id']}.md", mime="text/markdown")
disclaimer("safety")
