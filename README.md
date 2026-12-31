# Internal displacement in Somalia, 2016 to 2023

A small data project that cleans, checks and maps UNHCR displacement data for
Somalia. It shows when people were displaced, why, where they left and where they
went. It is a personal portfolio project by Muse Abdiwali Hersi, not a UNHCR product.

**[View the live dashboard](https://musehersi.github.io/somalia-displacement-dashboard/)**

![Dashboard showing headline numbers, key findings, the monthly trend and reasons](docs/screenshot.png)

There are two versions of the dashboard, built from the same code:

- `app.py`: an interactive Streamlit app with filters for year, reason and region
- `docs/index.html`: a static one-page version that can be hosted on GitHub Pages

## Data sources

Both files were downloaded from HDX on 31 December 2026 and are unchanged in `data/raw/`.

| | Displacement records | Region and district boundaries |
|---|---|---|
| File | `unhcr-prmn-displacement-dataset.xlsx` | `som_admin_boundaries.geojson.zip` |
| Publisher | UNHCR, Protection and Return Monitoring Network (PRMN) | OCHA Somalia / OCHA FISS (COD-AB) |
| Page | [HDX: Somalia IDPs](https://data.humdata.org/dataset/somalia-internally-displaced-persons-idps) | [HDX: cod-ab-som](https://data.humdata.org/dataset/cod-ab-som) |
| Date range | January 2016 to August 2023 | Valid from 8 January 2025, reviewed 30 September 2026 |
| Updated on HDX | 16 October 2023 | 18 December 2026 |
| Licence | [CC BY](http://www.opendefinition.org/licenses/cc-by) | [CC BY-IGO 3.0](http://creativecommons.org/licenses/by/3.0/igo/legalcode) |

August 2023 is the newest data in the HDX file, although it was downloaded in 2026.

## How to run it

Needs Python 3.10 or newer. In PowerShell, from this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

.\.venv\Scripts\python.exe src/clean.py          # 1. clean the raw data
.\.venv\Scripts\python.exe src/analysis.py       # 2. check totals, print findings
.\.venv\Scripts\python.exe src/build_static.py   # 3. rebuild docs/index.html
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open `docs/index.html` in a browser to see the static page. It loads the Plotly
library from the internet.

## Files

| File | What it does |
|---|---|
| `src/clean.py` | Raw Excel file to tidy CSV, with row counts at each step |
| `src/analysis.py` | All calculations, total checks and key findings |
| `src/charts.py` | The charts, shared by both dashboards |
| `src/build_static.py` | Writes `docs/index.html` |
| `app.py` | The Streamlit dashboard |

## Method

1. **Standardise.** Columns get short names. Dates are parsed as day/month/year.
   The script stops if a column, reason or count is not what it expects.
2. **Check duplicates.** There are no exact duplicates in the raw file. This check
   runs before place names are changed. PRMN files some Qardho records under two
   regions, and after correction two pairs look identical although they are
   separate counts.
3. **Match place names to OCHA.** Three spellings change: Baidoa to Baydhaba,
   Kismayo to Kismaayo and Lasqoray to Laasqoray. Where the recorded region is not
   the one OCHA places the district in, OCHA's region is used. This is almost
   entirely Qardho, which PRMN often files under Nugaal and OCHA places in Bari.
4. **Keep what cannot be matched.** Nothing is guessed. Unmatched places are listed
   below and stay in the totals.
5. **Check the totals.** All seven views (month, reason, year and reason, and origin
   and arrival by region and district) add up to 8,602,874, the same as the raw file.

## Key findings

Figures cover January 2016 to August 2023.

1. **Drought displaced more people than conflict.** Drought accounts for 3,429,107
   displacements (40%), against 2,873,362 for conflict (33%). In 2022 alone, drought
   caused 1,179,371, or 65% of that year's total.
2. **Floods move people locally, drought and conflict move them further.** 96% of
   flood displacement stayed inside the same district, against 53% for conflict and
   45% for drought. Belet Weyne district alone took in 822,939, or 39% of all flood
   displacement.
3. **Banadir (Mogadishu) is the main destination.** It received 1,585,969 arrivals,
   18% of the national total. 84% came from other regions, led by Lower Shabelle
   with 980,275.

The three largest months were all mainly floods, and Belet Weyne was hit hardest each
time: October 2019 (363,358 displacements, 92% flood), May 2023 (345,149, 77% flood)
and April 2020 (323,445, 87% flood).

## Limits of the data

From UNHCR's [PRMN methodology note](https://data.unhcr.org/en/documents/download/53888)
(February 2017):

- **It counts movements, not the number of IDPs.** Someone displaced twice is counted
  twice. The totals must not be read as the current IDP population.
- **Coverage is partial.** PRMN does not capture every movement, and access and partner
  presence change over time. A low figure can mean low displacement or low monitoring.
- **One reason per movement.** Drought and conflict often act together, but only the
  main reason is recorded.

Seen in this file:

- **2023 stops in August**, so it cannot be compared with full years. This is the latest
  month in the HDX file. UNHCR has continued the monitoring under a new name, the
  Protection and Solutions Monitoring Network (PSMN), and publishes newer figures on its
  [data portal](https://data.unhcr.org/en/country/som).
- **A few records carry much of the total.** 102 records of 10,000 people or more are
  0.2% of rows but 34% of displacement. The largest is 255,576 people in one row
  (Belet Weyne floods, May 2023).
- **Large counts look like estimates.** 49% of counts of 1,000 or more divide exactly by
  six, against about 17% expected by chance. This suggests household counts multiplied
  by six, but the source does not confirm it.
- **Some places have no OCHA district.** Banadir is recorded as one place instead of by
  city district, so it ranks high in district charts. Badhan and Dhahar are not in the
  OCHA file. All three still count in their region.
- **One record has no arrival place** (3 people, entered as `0`). It is kept as
  "Unknown" and cannot appear on the arrivals map.

The boundaries and names shown do not imply official endorsement or acceptance by the
United Nations.
