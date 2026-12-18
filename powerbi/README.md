# Power BI Integration

## Phase status

Power BI-ready data, a star-schema design, DAX measure definitions, a six-page
report blueprint, and manual import instructions are prepared. **No `.pbix`
file was created.** Power BI Desktop was not available in the checked
workspace command, app-package, or registered-installation locations, so
model and visual validation inside Power BI is pending.

## Regenerate the data tables

Run from the project root in PowerShell:

```powershell
.\.venv\Scripts\python.exe .\powerbi\prepare_powerbi_data.py
```

The script reads the verified cleaned matches/deliveries and Phase 3
player/team/season outputs. It writes these CSVs to `Data/powerbi/`:

- `DimTeam.csv`
- `DimPlayer.csv`
- `DimSeason.csv`
- `DimVenue.csv`
- `FactMatches.csv`
- `FactTeamMatch.csv`
- `FactTeamInnings.csv`
- `FactBatting.csv`
- `FactBowling.csv`

The same command regenerates [`star_schema.png`](star_schema.png). It verifies
primary/grain keys, match and team references, row counts, match/innings run
totals, batting runs, bowler wickets, team wins, team match counts, and season
coverage before writing exports. It does not write to raw, cleaned, analytical,
SQL, or Streamlit files.

## Manual Power BI Desktop steps

1. Install/open Microsoft Power BI Desktop. It was not found in the current
   environment; install it locally if you want to produce the actual report.
2. Run the export command above.
3. In Power BI Desktop, choose **Home → Get data → Text/CSV** and load all
   nine CSVs from `Data\powerbi\`. Promote headers if prompted and confirm key
   columns are whole numbers, `MatchDate` is a date, measures are numeric, and
   dimension labels are text.
4. In Model view, create the relationships exactly as listed in
   [`relationships.md`](relationships.md). Use one-to-many, active,
   single-direction relationships; do not add direct role relationships from
   `DimTeam` to match team/winner columns.
5. Create the measures from [`dax_measures.dax`](dax_measures.dax). Select the
   appropriate table, choose **New measure**, and paste one measure at a time.
   The `.dax` file is a measure reference, not a DAX query to run as one batch.
6. Create the six report pages using
   [`dashboard_blueprint.md`](dashboard_blueprint.md). Check that season,
   team, venue, and player slicers filter the intended visuals.
7. Save the finished report as `powerbi\IPL_Edge_Analytics.pbix`. This file
   remains a manual deliverable until Power BI Desktop is available and the
   report is saved and checked.

## Design and definitions

- [`data_model_documentation.md`](data_model_documentation.md): tables, grains,
  data lineage, measures, and reconciliation rules.
- [`relationships.md`](relationships.md): keys, cardinalities, and filter
  direction.
- [`dashboard_blueprint.md`](dashboard_blueprint.md): visuals and interactions
  for each report page.
- [`dax_measures.dax`](dax_measures.dax): paste-ready measures with comments
  about aggregation logic.

All DAX expressions are prepared but were not executed in Power BI. Existing
Python tests validate the project, not the Power BI semantic model or visuals.
