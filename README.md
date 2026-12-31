# Internal displacement in Somalia, 2016 to 2026

A small data project that cleans, checks and maps UNHCR displacement data for
Somalia. It shows when people were displaced, why, where they left and where they
went. It is a personal portfolio project by Muse Abdiwali Hersi, not a UNHCR product.

**[View the live dashboard](https://musehersi.github.io/somalia-displacement-dashboard/)**

![Dashboard showing headline numbers, key findings and the monthly trend](docs/screenshot.png)

There are two versions of the dashboard, built from the same code:

- `app.py`: an interactive Streamlit app with filters for year, reason and region
- `docs/index.html`: a static one-page version, hosted on GitHub Pages

## Data sources

Both files were downloaded on 31 December 2026.

| | Displacement records | Region and district boundaries |
|---|---|---|
| Publisher | UNHCR Somalia, Protection and Solutions Monitoring Network (PSMN), formerly the Protection and Return Monitoring Network (PRMN) | OCHA Somalia / OCHA FISS (COD-AB) |
| Source | [UNHCR's GitHub site](https://unhcr.github.io/dataviz-somalia-prmn/) ([Excel file](https://unhcr.github.io/dataviz-somalia-prmn/data/UNHCR-PRMN-Displacement-Dataset.xlsx)), linked from the [PSMN Q2 2026 report](https://www.ecoi.net/en/file/local/2142864/UNHCR%20Somalia%20PSMN%20report%202026%20Q2.pdf) | [HDX: cod-ab-som](https://data.humdata.org/dataset/cod-ab-som) |
| Date range | January 2016 to November 2026 | Valid from 8 January 2025, reviewed 30 September 2026 |
| Last updated | 15 December 2026 | 18 December 2026 |
| Licence | None stated with the file. An [older edition on HDX](https://data.humdata.org/dataset/somalia-internally-displaced-persons-idps) (to August 2023) is CC BY. | [CC BY-IGO 3.0](http://creativecommons.org/licenses/by/3.0/igo/legalcode) |

Because no licence is stated, UNHCR's raw file is not stored in this repository. Only
totals by month, route and reason are included, with credit to UNHCR.

## How to run it

Needs Python 3.10 or newer. In PowerShell, from this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

To rebuild everything from the raw data, download UNHCR's Excel file from the link above
and save it as `data/raw/unhcr-prmn-displacement-dataset-2026-12.xlsx`. UNHCR updates the
file, so a later download can give different figures. Then run:

```powershell
.\.venv\Scripts\python.exe src/clean.py          # 1. clean the raw data
.\.venv\Scripts\python.exe src/analysis.py       # 2. check totals, print findings
.\.venv\Scripts\python.exe src/build_static.py   # 3. rebuild docs/index.html
```

## Files

| File | What it does |
|---|---|
| `src/clean.py` | Raw Excel file to tidy CSV, with row counts at each step |
| `src/analysis.py` | All calculations, total checks and key findings |
| `src/charts.py` | The charts, shared by both dashboards |
| `src/build_static.py` | Writes `docs/index.html` |
| `app.py` | The Streamlit dashboard |

## Method

1. **Standardise.** Columns get short names. The script stops if a column, date, reason or
   count is not what it expects. Four records with 0 people are removed.
2. **Keep repeated rows.** 95,682 rows (1,283,974 people) are identical to another row.
   Rows are household or group reports without an ID, so two similar families give the same
   row. I tested this against the older HDX file, where UNHCR had already added the records
   up. For routes with repeated rows, 97% of UNHCR's totals match when repeats are kept and
   none match when they are dropped.
3. **Match place names to OCHA.** Three spellings change: Baidoa to Baydhaba, Kismayo to
   Kismaayo and Lasqoray to Laasqoray. Where the recorded region is not the one OCHA places
   the district in, OCHA's region is used. This is almost entirely Qardho, which UNHCR often
   files under Nugaal and OCHA places in Bari.
4. **Keep what cannot be matched.** Nothing is guessed. Unmatched places stay in the totals.
5. **Add up** by month, route and reason: 263,690 records become 28,078 rows.
6. **Check the totals.** All seven views (month, reason, year and reason, and origin and
   arrival by region and district) add up to 12,016,962, the same as the raw file.
7. **Check against UNHCR's reports.** Q2 2024 and Q2 2025 match the published 148K and 76K.
   Q1 and Q2 2026 are within 0.4% of the published 510,788 and 216,979.

## Key findings

Figures cover January 2016 to November 2026.

1. **Drought is the biggest driver, and led again in 2026.** Drought accounts for 4,352,777
   displacements (36%), against 30% for conflict and 30% for floods. From January to
   November 2026 it displaced 589,914, or 66% of all displacement, against 199,300 in the
   same months of 2025.
2. **Floods are sudden and local.** November 2023 was the largest month, with 1,182,611
   displacements (97% flood), 3.3 times the next largest. 94% of flood displacement stayed
   inside the same district, against 53% for conflict and 49% for drought.
3. **Banadir (Mogadishu) is the main destination.** It received 1,827,322 arrivals, 15% of
   the national total. 82% came from other regions, led by Lower Shabelle with 1,103,018.

## Limits of the data

From UNHCR's [2017 methodology note](https://data.unhcr.org/en/documents/download/53888)
and the Q2 2026 report:

- **It counts movements, not the number of IDPs.** Someone displaced twice is counted
  twice. The totals must not be read as the current IDP population.
- **Coverage is partial and has changed.** UNHCR listed 39 local partners in 2017 and 10 in
  2026. Lower totals since 2024 may partly reflect less monitoring, so compare years with
  care.
- **One reason per movement.** Drought and conflict often act together, but only the main
  reason is recorded.

Seen in this file:

- **2026 stops in November**, so it is not a full year.
- **A few records carry much of the total.** 118 records of 10,000 people or more are 0.04%
  of rows but 25% of displacement.
- **Large counts look like estimates.** 81% of counts of 1,000 or more divide exactly by
  six, against about 17% expected by chance. This suggests household counts multiplied by
  six, but the source does not confirm it.
- **2024 looks unusual.** Drought falls to 8,356, from 525,076 in 2023, while "Other" rises
  to 105,784, its highest year. Part of this could be a change in how reasons were recorded.
- **2016 differs between editions.** This file has 26% less displacement in 2016 than the
  older HDX file. From 2017 to 2022 the two are within 2% each year.
- **Some places have no OCHA district.** Banadir is recorded as one place instead of by city
  district, so it ranks high in district charts. Badhan and Dhahar are not in the OCHA file.
  All three still count in their region.
- **Some places are blank.** 14,944 people have no arrival district and 1,691 no origin
  district. They are kept as "Unknown". Only 3 people have no arrival region.

The boundaries and names shown do not imply official endorsement or acceptance by the
United Nations.
