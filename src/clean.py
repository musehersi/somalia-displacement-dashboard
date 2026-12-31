"""Step 1: turn the raw UNHCR displacement file into one tidy CSV.

Run from the project folder:  python src/clean.py   (takes about a minute)

Reads   data/raw/unhcr-prmn-displacement-dataset-2026-12.xlsx  (UNHCR)
        data/raw/som_admin_boundaries.geojson.zip              (OCHA)
Writes  data/clean/displacement_clean.csv  (one row per month, route, reason)
        data/clean/regions.geojson         (light map outlines)

No numbers are estimated or filled in. If a value cannot be fixed with
certainty it is kept, labelled and printed.
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PRMN = ROOT / "data/raw/unhcr-prmn-displacement-dataset-2026-12.xlsx"
RAW_BOUNDARIES = ROOT / "data/raw/som_admin_boundaries.geojson.zip"
CLEAN_CSV = ROOT / "data/clean/displacement_clean.csv"
CLEAN_REGIONS = ROOT / "data/clean/regions.geojson"

# Original column name -> short, consistent name.
# "arrival" is where people are now; "origin" is where they left.
COLUMN_NAMES = {
    "Month End": "month_end",
    "CurrentMapRegion": "arrival_region",
    "CurrentMapDistrict": "arrival_district",
    "PreviousRegion": "origin_region",
    "PreviousDistrict": "origin_district",
    "Reason": "reason",
    "TotalIndividuals": "individuals",
}

REASON_NAMES = {
    "Conflict/Insecurity": "Conflict",
    "Drought": "Drought",
    "Flood": "Flood",
    "Other": "Other",
}

# UNHCR spelling -> OCHA spelling, for places that are clearly the same.
DISTRICT_SPELLINGS = {
    "Baidoa": "Baydhaba",
    "Kismayo": "Kismaayo",
    "Lasqoray": "Laasqoray",
}

UNKNOWN = "Unknown"


def report(step, before, after):
    """Print the row count before and after a cleaning step."""
    print(f"{step:<34} {before:>7,} -> {after:>7,} rows ({after - before:+,})")


def load_raw():
    """Read the Excel sheet and give the columns standard names."""
    df = pd.read_excel(RAW_PRMN)
    report("1. Load Excel file", len(df), len(df))

    # Stop if UNHCR changes the layout, instead of producing wrong results.
    missing = set(COLUMN_NAMES) - set(df.columns)
    if missing:
        raise ValueError(f"Columns missing from the UNHCR file: {missing}")

    # Count repeated rows on ALL original columns, before any are removed.
    count_repeats(df)

    df = df.rename(columns=COLUMN_NAMES)[list(COLUMN_NAMES.values())]
    report("2. Standardise column names", len(df), len(df))
    return df


def count_repeats(df):
    """Report repeated rows, but keep them.

    Each row is one household or group report, without an ID. Two families
    of the same size on the same route in the same week give identical rows,
    so a repeat is not proof of a mistake.

    This was tested against the older UNHCR file on HDX, which holds the same
    data already added up. For routes with repeated rows, 97% of UNHCR's
    totals match when repeats are kept, and none match when they are dropped.
    """
    repeats = df[df.duplicated()]
    print(f"   Repeated rows: {len(repeats):,} "
          f"({repeats['TotalIndividuals'].sum():,} people). Kept, see count_repeats().")


def parse_values(df):
    """Check dates, shorten reason labels and remove rows with no people."""
    before = len(df)

    # Raises an error if any date cannot be read.
    df["month_end"] = pd.to_datetime(df["month_end"])

    unexpected = set(df["reason"]) - set(REASON_NAMES)
    if unexpected:
        raise ValueError(f"Unexpected reasons: {unexpected}")
    df["reason"] = df["reason"].map(REASON_NAMES)

    if df["individuals"].isna().any() or (df["individuals"] < 0).any():
        raise ValueError("Found missing or negative people counts")

    # A record of 0 people adds nothing to any total.
    df = df[df["individuals"] > 0].copy()

    report("3. Dates, reasons, empty records", before, len(df))
    return df


def fix_places(df, districts):
    """Match region and district names to the OCHA boundary file."""
    before = len(df)
    region_of = districts.set_index("adm2_name")["adm1_name"].to_dict()
    known_regions = set(districts["adm1_name"])

    for side in ["arrival", "origin"]:
        region, district = f"{side}_region", f"{side}_district"

        # Some places are blank. Keep the people and label the place.
        for column in [region, district]:
            df[column] = df[column].str.strip().fillna(UNKNOWN)

        df[district] = df[district].replace(DISTRICT_SPELLINGS)

        # If the recorded region is not the one OCHA puts the district in,
        # use OCHA's region: the district is the more specific information.
        ocha_region = df[district].map(region_of)
        wrong = ocha_region.notna() & (ocha_region != df[region])
        if wrong.any():
            print(f"\n   {side}: region changed to match OCHA")
            changes = df[wrong].assign(new_region=ocha_region[wrong])
            print_places(changes, [district, region, "new_region"])
            df.loc[wrong, region] = ocha_region[wrong]

        # List whatever still has no match in the boundary file.
        for column, known in [(region, known_regions), (district, set(region_of))]:
            unmatched = df[~df[column].isin(known)]
            if len(unmatched):
                print(f"\n   {side}: no match in OCHA file for {column}")
                print_places(unmatched, [column])

    print()
    report("4. Fix region and district names", before, len(df))
    return df


def print_places(df, columns):
    """Print rows and people for each combination of place names."""
    table = df.groupby(columns)["individuals"].agg(rows="size", people="sum")
    print("      " + table.reset_index().to_string(index=False).replace("\n", "\n      "))


def combine(df):
    """Add up records with the same month, route and reason.

    The dashboard only needs these totals. It makes the file about ten times
    smaller, and means no household-level records are published.
    """
    before = len(df)
    keys = [column for column in df.columns if column != "individuals"]
    df = df.groupby(keys, as_index=False)["individuals"].sum()
    df.insert(1, "year", df["month_end"].dt.year)
    report("5. Add up by month, route, reason", before, len(df))
    return df


def save_region_outlines():
    """Save a small version of the 18 region outlines for the web map."""
    regions = gpd.read_file(f"zip://{RAW_BOUNDARIES}!som_admin1.geojson")
    regions = regions[["adm1_pcode", "adm1_name", "geometry"]]

    # simplify_coverage removes detail but keeps shared borders joined up.
    # 0.01 degrees is about 1 km, which is invisible at country scale.
    regions["geometry"] = regions.geometry.simplify_coverage(0.01)

    # Plotly needs outer rings drawn clockwise, or it fills the whole globe.
    regions["geometry"] = regions.geometry.orient_polygons(exterior_cw=True)

    # Four decimals is about 10 m, and keeps the file small.
    CLEAN_REGIONS.unlink(missing_ok=True)
    regions.to_file(CLEAN_REGIONS, driver="GeoJSON", COORDINATE_PRECISION=4,
                    RFC7946="NO")
    print(f"Saved {CLEAN_REGIONS.relative_to(ROOT)} ({len(regions)} regions)")


def main():
    districts = gpd.read_file(f"zip://{RAW_BOUNDARIES}!som_admin2.geojson")

    df = load_raw()
    raw_people = df["individuals"].sum()
    df = parse_values(df)
    df = fix_places(df, districts)
    df = combine(df)

    # Final check: cleaning must not silently gain or lose people.
    clean_people = df["individuals"].sum()
    print(f"\nPeople in raw file: {raw_people:,}")
    print(f"People after clean: {clean_people:,} ({clean_people - raw_people:+,})")

    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_CSV, index=False, date_format="%Y-%m-%d")
    print(f"Saved {CLEAN_CSV.relative_to(ROOT)} ({len(df):,} rows)")
    save_region_outlines()


if __name__ == "__main__":
    main()
