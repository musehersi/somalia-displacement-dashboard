"""Step 2: calculate the figures shown in the dashboard.

Run from the project folder:  python src/analysis.py

Each function takes the clean table and returns a small summary table. The
Streamlit app calls the same functions on filtered data, so every view uses
the same calculations.

"side" is either "arrival" (where people went) or "origin" (where they left).
"level" is either "region" or "district".
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV = ROOT / "data/clean/prmn_displacement_clean.csv"

# Fixed order, so each reason keeps its place and colour in every chart.
REASONS = ["Conflict", "Drought", "Flood", "Other"]
UNKNOWN = "Unknown"


def load_clean():
    """Load the CSV made by clean.py."""
    return pd.read_csv(CLEAN_CSV, parse_dates=["month_end"])


def monthly_totals(df):
    """People displaced in each month.

    A month with no records is left empty, not set to 0. The line chart then
    shows a gap there (for example when only 2017 and 2020 are selected).
    """
    totals = df.groupby("month_end")["individuals"].sum()
    return totals.asfreq("ME").reset_index()


def reason_totals(df):
    """People displaced by each reason, with the share of the total."""
    totals = df.groupby("reason")["individuals"].sum()
    totals = totals.reindex(REASONS, fill_value=0).reset_index()
    totals["share"] = totals["individuals"] / totals["individuals"].sum()
    return totals


def yearly_reasons(df):
    """People displaced by year (rows) and reason (columns)."""
    table = df.pivot_table(index="year", columns="reason", values="individuals",
                           aggfunc="sum", fill_value=0)
    return table.reindex(columns=REASONS, fill_value=0)


def place_totals(df, side, level):
    """People displaced per region or district, largest first."""
    column = f"{side}_{level}"
    totals = df.groupby(column, as_index=False)["individuals"].sum()
    totals = totals.rename(columns={column: "place"})
    return totals.sort_values("individuals", ascending=False, ignore_index=True)


def top_places(df, side, level, n=10):
    """The n largest known places."""
    totals = place_totals(df, side, level)
    return totals[totals["place"] != UNKNOWN].head(n)


def same_place_share(df, level):
    """Share of people who stayed inside the region or district they left."""
    stayed = df[f"arrival_{level}"] == df[f"origin_{level}"]
    return df.loc[stayed, "individuals"].sum() / df["individuals"].sum()


def peak_notes(df, n=3):
    """One sentence on each of the n largest months, largest first.

    Each note names the main reason, and the district that took in the most
    people displaced for that reason.
    """
    monthly = df.groupby("month_end")["individuals"].sum().nlargest(n)
    notes = []
    for month, total in monthly.items():
        in_month = df[df["month_end"] == month]
        by_reason = in_month.groupby("reason")["individuals"].sum()
        reason, people = by_reason.idxmax(), by_reason.max()
        place = place_totals(in_month[in_month["reason"] == reason],
                             "arrival", "district").iloc[0]
        notes.append(
            f"{month:%B %Y} ({total:,}): {people / total:.0%} {reason.lower()}. "
            f"{place['place']} took in {place['individuals']:,} of these people, "
            f"{place['individuals'] / total:.0%} of the month's total."
        )
    return notes


def check_totals(df):
    """Check that every view adds up to the same number of people."""
    total = df["individuals"].sum()
    views = {
        "by month": monthly_totals(df)["individuals"].sum(),
        "by reason": reason_totals(df)["individuals"].sum(),
        "by year and reason": yearly_reasons(df).to_numpy().sum(),
        "by arrival region": place_totals(df, "arrival", "region")["individuals"].sum(),
        "by origin region": place_totals(df, "origin", "region")["individuals"].sum(),
        "by arrival district": place_totals(df, "arrival", "district")["individuals"].sum(),
        "by origin district": place_totals(df, "origin", "district")["individuals"].sum(),
    }
    print(f"All records: {total:,}")
    for name, value in views.items():
        print(f"  {name:<20} {value:>10,}  {'OK' if value == total else 'MISMATCH'}")
        if value != total:
            raise ValueError(f"The total {name} does not match all records")

    # The map cannot show people whose region was not recorded.
    unknown = df.loc[df["arrival_region"] == UNKNOWN, "individuals"].sum()
    print(f"  Not on the arrival map (region not recorded): {unknown:,}")


def key_findings(df):
    """The three main findings. Every figure is calculated from the data."""
    total = df["individuals"].sum()

    # 1. The biggest driver, and the year it hit hardest.
    reasons = reason_totals(df).set_index("reason")
    drought = yearly_reasons(df)["Drought"]
    year = drought.idxmax()
    year_total = df.loc[df["year"] == year, "individuals"].sum()

    # 2. How far people move in floods compared with other reasons.
    floods = df[df["reason"] == "Flood"]
    flood_place = top_places(floods, "arrival", "district").iloc[0]
    conflict_local = same_place_share(df[df["reason"] == "Conflict"], "district")
    drought_local = same_place_share(df[df["reason"] == "Drought"], "district")

    # 3. Who arrives in Banadir, the region that contains Mogadishu.
    banadir = df[df["arrival_region"] == "Banadir"]
    arrivals = banadir["individuals"].sum()
    outside = banadir[banadir["origin_region"] != "Banadir"]
    source = top_places(outside, "origin", "region").iloc[0]

    return [
        (
            "Drought displaced more people than conflict",
            f"Drought accounts for {reasons.loc['Drought', 'individuals']:,} "
            f"displacements ({reasons.loc['Drought', 'share']:.0%}), against "
            f"{reasons.loc['Conflict', 'individuals']:,} for conflict "
            f"({reasons.loc['Conflict', 'share']:.0%}). In {year} alone, drought "
            f"caused {drought[year]:,}, or {drought[year] / year_total:.0%} of "
            f"that year's total.",
        ),
        (
            "Floods move people locally, drought and conflict move them further",
            f"{same_place_share(floods, 'district'):.0%} of flood displacement "
            f"stayed inside the same district, against {conflict_local:.0%} for "
            f"conflict and {drought_local:.0%} for drought. {flood_place['place']} "
            f"district alone took in {flood_place['individuals']:,}, or "
            f"{flood_place['individuals'] / floods['individuals'].sum():.0%} of "
            f"all flood displacement.",
        ),
        (
            "Banadir (Mogadishu) is the main destination",
            f"Banadir received {arrivals:,} arrivals, {arrivals / total:.0%} of the "
            f"national total. {outside['individuals'].sum() / arrivals:.0%} came "
            f"from other regions, led by {source['place']} with "
            f"{source['individuals']:,}.",
        ),
    ]


def main():
    df = load_clean()
    print(f"Period: {df['month_end'].min():%B %Y} to {df['month_end'].max():%B %Y}\n")
    check_totals(df)

    print("\nBy reason\n", reason_totals(df).to_string(index=False))
    print("\nBy year and reason\n", yearly_reasons(df).to_string())
    print("\nTen largest months\n",
          monthly_totals(df).nlargest(10, "individuals").to_string(index=False))
    for side in ["origin", "arrival"]:
        for level in ["region", "district"]:
            print(f"\nTop 10 {side} {level}s\n",
                  top_places(df, side, level).to_string(index=False))

    print("\nKEY FINDINGS")
    for number, (title, text) in enumerate(key_findings(df), start=1):
        print(f"{number}. {title}.\n   {text}")

    print("\nLARGEST PEAKS")
    for note in peak_notes(df):
        print(f"- {note}")


if __name__ == "__main__":
    main()
