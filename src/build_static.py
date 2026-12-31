"""Step 4: build the one-page static version for GitHub Pages.

Run from the project folder:  python src/build_static.py

Writes docs/index.html. It uses the same calculations and charts as the
Streamlit app, but shows all the data with no filters. The page loads the
Plotly library from its public CDN, so it needs an internet connection.
"""

from html import escape

import analysis
import charts

REPO = "https://github.com/musehersi/somalia-displacement-dashboard"
OUTPUT = analysis.ROOT / "docs/index.html"

STYLE = """
* { box-sizing: border-box; }
body { margin: 0; background: #f5f6f7; color: #191919;
       font: 16px/1.5 "Segoe UI", Arial, sans-serif; }
main { max-width: 1120px; margin: 0 auto; padding: 32px 16px; }
h1 { margin: 0 0 4px; line-height: 1.2; }
h2 { margin: 0 0 8px; font-size: 1.1rem; }
p { margin: 0 0 8px; max-width: 75ch; }
.note { color: #595959; font-size: .9rem; }
.grid { display: grid; gap: 16px; margin-top: 16px; }
.two { grid-template-columns: repeat(auto-fit, minmax(min(100%, 440px), 1fr)); }
.three { grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); }
.kpis { grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); }
.card { background: #fff; border: 1px solid #e0e0e0; border-radius: 8px;
        padding: 16px; min-width: 0; }
.card strong { display: block; font-size: 1.6rem; line-height: 1.3; }
ul { margin: 0; padding-left: 20px; }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
th, td { padding: 6px 12px; text-align: right; border-bottom: 1px solid #e6e6e6; }
th:first-child { text-align: left; }
"""


def chart_card(title, figure, note="", extra=""):
    """Wrap one chart in a titled box. "extra" is HTML shown under the chart."""
    chart = figure.to_html(full_html=False, include_plotlyjs=False,
                           config={"displayModeBar": False, "responsive": True})
    note = f'<p class="note">{escape(note)}</p>' if note else ""
    return f'<section class="card"><h2>{escape(title)}</h2>{note}{chart}{extra}</section>'


def kpi_card(label, value, note=""):
    """One headline number, with an optional line explaining it."""
    note = f'<span class="note">{escape(note)}</span>' if note else ""
    return f'<div class="card">{escape(label)}<strong>{escape(value)}</strong>{note}</div>'


def year_table(df):
    """The figures behind the charts, for people who cannot use the charts."""
    table = analysis.yearly_reasons(df)
    table["Total"] = table.sum(axis=1)
    table.loc["All years"] = table.sum()
    table = table.rename_axis(index="Year", columns=None).reset_index()
    return table.to_html(index=False, border=0, justify="right",
                         formatters={c: "{:,}".format for c in table.columns[1:]})


def main():
    df = analysis.load_clean()
    monthly = analysis.monthly_totals(df)
    reasons = analysis.reason_totals(df)
    first, last = df["month_end"].min(), df["month_end"].max()
    peak = monthly.loc[monthly["individuals"].idxmax()]
    main_reason = reasons.loc[reasons["individuals"].idxmax()]
    top_arrival = analysis.top_places(df, "arrival", "region").iloc[0]

    kpis = "".join([
        kpi_card("Displacements", f"{df['individuals'].sum():,}"),
        kpi_card(f"Main reason ({main_reason['share']:.0%})", main_reason["reason"]),
        kpi_card(f"Peak month ({peak['individuals']:,.0f})", f"{peak['month_end']:%b %Y}"),
        kpi_card(f"Top destination ({top_arrival['individuals']:,})", top_arrival["place"]),
        kpi_card("Stayed in same district",
                 f"{analysis.same_place_share(df, 'district'):.0%}",
                 "Share of all displacements that ended in the district where they began."),
    ])
    findings = "".join(
        f'<div class="card"><h2>{escape(title)}</h2><p>{escape(text)}</p></div>'
        for title, text in analysis.key_findings(df)
    )

    peaks = "<h2>Largest peaks</h2><ul>" + "".join(
        f"<li>{escape(note)}</li>" for note in analysis.peak_notes(df)) + "</ul>"

    # Four "top 10" charts: origin and destination, by region and by district.
    top_charts = "".join(
        chart_card(f"Top 10 {name} {level}s",
                   charts.top_places_chart(analysis.top_places(df, side, level)))
        for level in ["region", "district"]
        for side, name in [("origin", "origin"), ("arrival", "destination")]
    )

    # Ask Plotly for the script tag that matches the installed version.
    plotly_script = charts.go.Figure().to_html(
        full_html=False, include_plotlyjs="cdn").split("<div id=")[0]
    plotly_script = plotly_script[plotly_script.index("<script"):]

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Internal displacement in Somalia</title>
<style>{STYLE}</style>
{plotly_script}
</head>
<body><main>
<h1>Internal displacement in Somalia</h1>
<p>Built by Muse Abdiwali Hersi. <a href="{REPO}">See the code on GitHub</a></p>
<p class="note">UNHCR Protection and Return Monitoring Network (PRMN),
{first:%B %Y} to {last:%B %Y}. Figures count displacements, so a person who moved
twice is counted twice. {last:%B %Y} is the latest month in the PRMN file on HDX.
UNHCR publishes newer figures from the same network, now called PSMN, on its
<a href="https://data.unhcr.org/en/country/som">data portal</a>.</p>
<div class="grid kpis">{kpis}</div>
<div class="grid three">{findings}</div>
<div class="grid">{chart_card("Displacements per month", charts.trend_chart(monthly), extra=peaks)}</div>
<div class="grid two">
{chart_card("By reason", charts.reason_chart(reasons))}
{chart_card("By year and reason", charts.yearly_chart(analysis.yearly_reasons(df)))}
</div>
<div class="grid">{chart_card(
    "Arrivals by region",
    charts.region_map(analysis.place_totals(df, "arrival", "region")),
    "Banadir (Mogadishu) is the very small region on the south-east coast.")}</div>
<div class="grid two">{top_charts}</div>
<p class="note">PRMN records Banadir as one place, not as separate city districts.</p>
<div class="grid"><section class="card"><h2>Displacements by year and reason</h2>
<div class="scroll">{year_table(df)}</div></section></div>
<p class="note" style="margin-top:16px">Sources:
<a href="https://data.humdata.org/dataset/somalia-internally-displaced-persons-idps">UNHCR
PRMN</a> (CC BY) and
<a href="https://data.humdata.org/dataset/cod-ab-som">OCHA Somalia boundaries</a>
(CC BY-IGO), via HDX. The boundaries and names shown do not imply official endorsement
or acceptance by the United Nations. This is a personal portfolio project, not a UNHCR
product.</p>
</main>
<script>
// Charts are drawn while the page is still loading, so some are measured before
// the layout is final. Ask Plotly to fit them again once everything is in place.
window.addEventListener("load", () => window.dispatchEvent(new Event("resize")));
</script>
</body>
</html>
"""
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(page, encoding="utf-8")
    print(f"Saved {OUTPUT.relative_to(analysis.ROOT)} ({OUTPUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
