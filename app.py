"""Step 3: the interactive dashboard.

Run from the project folder:  streamlit run app.py
"""

import sys
from pathlib import Path

import streamlit as st

# Let Python find the modules in src/.
sys.path.insert(0, str(Path(__file__).parent / "src"))

import analysis  # noqa: E402
import charts  # noqa: E402

st.set_page_config(page_title="Internal displacement in Somalia", layout="wide")


@st.cache_data
def load_data():
    """Load the clean CSV once and reuse it each time a filter changes."""
    return analysis.load_clean()


def show(figure, key):
    """Draw a Plotly figure at full width with its own styling.

    The key is a unique name. Without it Streamlit stops with an error when
    two charts are identical, for example when everyone stayed in one region.
    """
    st.plotly_chart(figure, width="stretch", theme=None, key=key,
                    config={"displayModeBar": False})


data = load_data()
first, last = data["month_end"].min(), data["month_end"].max()

st.title("Internal displacement in Somalia")
st.markdown("Built by Muse Abdiwali Hersi. [See the code on GitHub](https://github.com/musehersi/somalia-displacement-dashboard)")
st.caption(
    f"UNHCR Protection and Return Monitoring Network (PRMN), {first:%B %Y} to "
    f"{last:%B %Y}. Figures count displacements, so a person who moved twice is "
    f"counted twice. {last:%B %Y} is the latest month in the PRMN file on HDX. "
    "UNHCR publishes newer figures from the same network, now called PSMN, on its "
    "[data portal](https://data.unhcr.org/en/country/som)."
)

# --- Filters. An empty filter means "no restriction". -----------------------
regions = sorted(set(data["arrival_region"]) | set(data["origin_region"]))
regions = [region for region in regions if region != analysis.UNKNOWN]

col_year, col_reason, col_region, col_side = st.columns([2, 2, 2, 1.4])
years = col_year.multiselect("Year", sorted(data["year"].unique()), placeholder="All years")
reasons = col_reason.multiselect("Reason", analysis.REASONS, placeholder="All reasons")
chosen = col_region.multiselect("Region", regions, placeholder="All regions")
side_label = col_side.radio("Region means", ["Destination", "Origin"], horizontal=True,
                            help="Sets what the region filter and the map refer to.")
side = "arrival" if side_label == "Destination" else "origin"

df = data
if years:
    df = df[df["year"].isin(years)]
if reasons:
    df = df[df["reason"].isin(reasons)]
if chosen:
    df = df[df[f"{side}_region"].isin(chosen)]

if df.empty:
    st.info("No displacement was recorded for this combination of filters.")
    st.stop()

# --- Headline numbers -------------------------------------------------------
monthly = analysis.monthly_totals(df)
by_reason = analysis.reason_totals(df)
peak = monthly.loc[monthly["individuals"].idxmax()]
main_reason = by_reason.loc[by_reason["individuals"].idxmax()]
top_arrival = analysis.top_places(df, "arrival", "region").iloc[0]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Displacements", f"{df['individuals'].sum():,}")
k2.metric(f"Main reason ({main_reason['share']:.0%})", main_reason["reason"])
k3.metric(f"Peak month ({peak['individuals']:,.0f})", f"{peak['month_end']:%b %Y}")
k4.metric(f"Top destination ({top_arrival['individuals']:,})", top_arrival["place"])
k5.metric("Stayed in same district", f"{analysis.same_place_share(df, 'district'):.0%}")
k5.caption("Share of all displacements that ended in the district where they began.")

# --- Charts -----------------------------------------------------------------
st.subheader("Displacements per month")
show(charts.trend_chart(monthly), "trend")
st.markdown("**Largest peaks**\n" + "".join(f"\n- {note}" for note in analysis.peak_notes(df)))

left, right = st.columns(2)
with left:
    st.subheader("By reason")
    show(charts.reason_chart(by_reason), "reason")
with right:
    st.subheader("By year and reason")
    show(charts.yearly_chart(analysis.yearly_reasons(df)), "yearly")

st.subheader(f"By region of {side_label.lower()}")
show(charts.region_map(analysis.place_totals(df, side, "region")), "map")

level = st.radio("Show top 10 by", ["Region", "District"], horizontal=True).lower()
left, right = st.columns(2)
with left:
    st.subheader("Where people left")
    origins = analysis.top_places(df, "origin", level)
    show(charts.top_places_chart(origins), "top_origin")
with right:
    st.subheader("Where people arrived")
    arrivals = analysis.top_places(df, "arrival", level)
    show(charts.top_places_chart(arrivals), "top_arrival")
if level == "district":
    st.caption("PRMN records Banadir as one place, not as separate city districts.")

# --- The numbers behind the charts ------------------------------------------
with st.expander("See the figures as a table"):
    st.dataframe(analysis.yearly_reasons(df), width="stretch")
    st.download_button("Download the filtered records (CSV)",
                       df.to_csv(index=False).encode("utf-8"),
                       "somalia_displacement_filtered.csv", "text/csv")

st.caption(
    "Sources: UNHCR PRMN (CC BY) and OCHA Somalia boundaries (CC BY-IGO), via HDX. "
    "The boundaries and names shown do not imply official endorsement or "
    "acceptance by the United Nations."
)
