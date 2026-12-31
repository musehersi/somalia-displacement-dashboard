"""Step 1: turn the raw UNHCR PRMN Excel file into one tidy CSV.

Run from the project folder:  python src/clean.py

Reads   data/raw/unhcr-prmn-displacement-dataset.xlsx   (UNHCR PRMN)
        data/raw/som_admin_boundaries.geojson.zip       (OCHA boundaries)
Writes  data/clean/prmn_displacement_clean.csv          (one row per record)
        data/clean/regions.geojson                      (light map outlines)

No numbers are estimated or filled in. If a value cannot be fixed with
certainty it is kept, labelled and printed.
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PRMN = ROOT / "data/raw/unhcr-prmn-displacement-dataset.xlsx"
RAW_BOUNDARIES = ROOT / "data/raw/som_admin_boundaries.geojson.zip"
CLEAN_CSV = ROOT / "data/clean/prmn_displacement_clean.csv"
CLEAN_REGIONS = ROOT / "data/clean/regions.geojson"

# Original column name -> short, consistent name.
# "arrival" is where people are now; "origin" is where they left.
COLUMN_NAMES = {
    "Month End": "month_end",
    "Year Week": "year_week",
    "Current (Arrival) Region": "arrival_region",
    "Current (Arrival) District": "arrival_district",
    "Previous (Departure) Region": "origin_region",
    "Previous (Departure) District": "origin_district",
    "Reason": "reason",
    "Current (Arrival) Priority Need": "priority_need",
    "Number of Individuals": "individuals",
}

REASON_NAMES = {
    "Conflict/Insecurity": "Conflict",
    "Drought related": "Drought",
    "Flood": "Flood",
    "Other": "Other",
}

# PRMN spelling -> OCHA spelling, for places that are clearly the same.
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
        raise ValueError(f"Columns missing from the PRMN file: {missing}")

    df = df.rename(columns=COLUMN_NAMES)[list(COLUMN_NAMES.values())]
    report("2. Standardise column names", len(df), len(df))
    return df


def parse_values(df):
    """Parse dates, shorten reason labels and check the people counts."""
    before = len(df)

    # The dates are text in day/month/year order. A bad date raises an error.
    df["month_end"] = pd.to_datetime(df["month_end"], format="%d/%m/%Y")
    df["year"] = df["month_end"].dt.year

    unexpected = set(df["reason"]) - set(REASON_NAMES)
    if unexpected:
        raise ValueError(f"Unexpected reasons: {unexpected}")
    df["reason"] = df["reason"].map(REASON_NAMES)

    if df["individuals"].isna().any() or (df["individuals"] <= 0).any():
        raise ValueError("Found missing, zero or negative people counts")

    report("3. Parse dates, reasons, counts", before, len(df))
    return df


def drop_duplicates(df):
    """Drop rows that are identical in every column.

    This runs BEFORE place names are fixed, on purpose. PRMN files some
    Qardho records under two regions. Once the region is corrected, two pairs
    of these rows happen to look identical, but they are separate counts, so
    dropping them would lose real people.
    """
    before = len(df)
    df = df.drop_duplicates().copy()
    report("4. Drop exact duplicates", before, len(df))
    return df


def fix_places(df, districts):
    """Match region and district names to the OCHA boundary file."""
    before = len(df)
    region_of = districts.set_index("adm2_name")["adm1_name"].to_dict()
    known_regions = set(districts["adm1_name"])

    for side in ["arrival", "origin"]:
        region, district = f"{side}_region", f"{side}_district"

        # A place recorded as 0 is not a place. Keep the people, label it.
        for column in [region, district]:
            df[column] = df[column].astype(str).str.strip()
            df[column] = df[column].replace("0", UNKNOWN)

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
    report("5. Fix region and district names", before, len(df))
    return df


def print_places(df, columns):
    """Print rows and people for each combination of place names."""
    table = df.groupby(columns)["individuals"].agg(rows="size", people="sum")
    print("      " + table.reset_index().to_string(index=False).replace("\n", "\n      "))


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
    df = drop_duplicates(df)
    df = fix_places(df, districts)

    # Final check: cleaning must not silently gain or lose people.
    clean_people = df["individuals"].sum()
    print(f"\nPeople in raw file: {raw_people:,}")
    print(f"People after clean: {clean_people:,} ({clean_people - raw_people:+,})")

    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    df = df.sort_values(["month_end", "year_week"], kind="stable")
    df.to_csv(CLEAN_CSV, index=False, date_format="%Y-%m-%d")
    print(f"Saved {CLEAN_CSV.relative_to(ROOT)} ({len(df):,} rows)")
    save_region_outlines()


if __name__ == "__main__":
    main()
