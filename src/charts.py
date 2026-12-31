"""The charts, shared by app.py and build_static.py.

Keeping them in one place means the live dashboard and the static page always
look the same. Each function takes a table from analysis.py and returns a
Plotly figure.
"""

import json

import pandas as pd
import plotly.graph_objects as go

from analysis import REASONS, ROOT

REGIONS_FILE = ROOT / "data/clean/regions.geojson"

# One fixed colour per reason. The first three were checked for
# colour-blind safety; "Other" is a neutral grey.
REASON_COLOURS = {
    "Conflict": "#ec4647",
    "Drought": "#f2a600",
    "Flood": "#257de0",
    "Other": "#8c8c8c",
}
BLUE = "#257de0"
BLUE_SCALE = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
INK, GRID = "#191919", "#e6e6e6"


def style(fig, height):
    """Apply the shared look: white background, light grid, plain font."""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="Segoe UI, Arial, sans-serif", size=13, color=INK),
        hoverlabel=dict(bgcolor="white", font_color=INK),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True, fixedrange=True)
    return fig


def trend_chart(monthly):
    """Line of people displaced per month, with the peak labelled.

    The axis ends at the last month with data, plus a small margin so the
    first and last points are not cut in half.
    """
    fig = go.Figure(go.Scatter(
        x=monthly["month_end"], y=monthly["individuals"],
        mode="lines+markers", line=dict(color=BLUE, width=2), marker=dict(size=4),
        hovertemplate="%{x|%B %Y}<br><b>%{y:,}</b> displacements<extra></extra>",
    ))
    peak = monthly.loc[monthly["individuals"].idxmax()]
    fig.add_annotation(
        x=peak["month_end"], y=peak["individuals"], yshift=12, showarrow=False,
        text=f"Peak: {peak['month_end']:%b %Y}, {peak['individuals']:,.0f}",
    )
    fig.update_yaxes(rangemode="tozero", tickformat="~s")
    margin = pd.Timedelta(days=20)
    fig.update_xaxes(showgrid=False, hoverformat="%B %Y",
                     range=[monthly["month_end"].min() - margin,
                            monthly["month_end"].max() + margin])
    fig.update_layout(hovermode="x")
    return style(fig, 340)


def reason_chart(totals):
    """Bar per reason, labelled with the number and the share."""
    totals = totals.iloc[::-1]  # Plotly draws from the bottom up
    fig = go.Figure(go.Bar(
        x=totals["individuals"], y=totals["reason"], orientation="h",
        marker_color=[REASON_COLOURS[r] for r in totals["reason"]],
        text=[f"{n:,} ({s:.0%})" for n, s in zip(totals["individuals"], totals["share"])],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: <b>%{x:,}</b><extra></extra>",
    ))
    # Leave room on the right for the labels.
    fig.update_xaxes(visible=False, range=[0, totals["individuals"].max() * 1.9])
    fig.update_yaxes(showgrid=False, ticksuffix="  ")
    return style(fig, 320)


def yearly_chart(table):
    """Stacked bar per year, split by reason."""
    fig = go.Figure()
    for reason in REASONS:
        fig.add_bar(
            x=table.index.astype(str), y=table[reason], name=reason,
            marker=dict(color=REASON_COLOURS[reason], line=dict(color="white", width=1)),
            hovertemplate=reason + ": <b>%{y:,}</b><extra></extra>",
        )
    fig.update_layout(barmode="stack", hovermode="x unified",
                      legend=dict(orientation="h", y=1.12, x=0, traceorder="normal"))
    fig.update_xaxes(showgrid=False, type="category")
    fig.update_yaxes(tickformat="~s")
    return style(fig, 320)


def region_map(totals):
    """Map of the 18 regions, darker where the total is higher."""
    outlines = json.loads(REGIONS_FILE.read_text(encoding="utf-8"))
    names = [f["properties"]["adm1_name"] for f in outlines["features"]]

    # A region with no records under the current filters has a total of 0.
    values = totals.set_index("place")["individuals"].reindex(names, fill_value=0)

    fig = go.Figure(go.Choropleth(
        geojson=outlines, featureidkey="properties.adm1_name",
        locations=names, z=values, zmin=0, colorscale=BLUE_SCALE,
        marker=dict(line=dict(color="white", width=1)),
        colorbar=dict(orientation="h", y=-0.08, thickness=12, len=0.7, tickformat="~s"),
        hovertemplate="%{location}: <b>%{z:,}</b><extra></extra>",
    ))
    # Banadir is often the darkest region but is tiny, so label it by name.
    # The position is only for the label: just offshore from Mogadishu.
    fig.add_trace(go.Scattergeo(
        lon=[45.5], lat=[1.9], mode="text", textposition="middle right",
        text=[f"Banadir: {values['Banadir']:,}"], hoverinfo="skip",
    ))
    fig.update_geos(fitbounds="locations", visible=False, projection_type="mercator")
    fig.update_layout(dragmode=False)
    return style(fig, 520)


def top_places_chart(totals):
    """Horizontal bars for the top places, largest at the top."""
    totals = totals.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=totals["individuals"], y=totals["place"], orientation="h",
        marker_color=BLUE, text=[f"{n:,}" for n in totals["individuals"]],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: <b>%{x:,}</b><extra></extra>",
    ))
    fig.update_xaxes(visible=False, range=[0, totals["individuals"].max() * 1.5])
    fig.update_yaxes(showgrid=False, type="category", ticksuffix="  ")
    return style(fig, 380)
