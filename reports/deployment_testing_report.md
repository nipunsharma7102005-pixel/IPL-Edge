# IPL Edge — Deployment Testing Report

## Deployment status

**No Render service has been created or deployed.** The Render dashboard opened
to its sign-in page and requires manual authentication. Runtime datasets and
model artifacts are included in the approved deployment-preparation changes;
the GitHub checkout will be functional once those changes are pushed.

No live URL is available. No Render build, runtime, or remote HTTP response has
been observed.

## Repository checks

| Check | Result |
| --- | --- |
| Current branch | `main` |
| Base commit before deployment prep | `2697e8cdd4707f3f2761e0ca02913605af2d12bc` |
| Local HEAD matched `origin/main` before deployment prep | PASS |
| Existing Render configuration | None before this phase |
| Render dashboard access | Manual sign-in required |

`render.yaml` has now been prepared for the `main` branch. It specifies the
Python web runtime, `pip install -r requirements.txt`, Streamlit binding to
`0.0.0.0:$PORT`, Python 3.14.10, and `/` health check. It has not been
validated by Render's Blueprint validator.

## Runtime files

The application resolves data relative to the project root using `Path`
objects and exact `Data/...` casing. The required local files exist and the
saved Random Forest model bundle loads in the current environment. They were
previously ignored and absent from the initial GitHub commit. The user
authorized publishing only these runtime files (not the raw source CSVs); the
Phase 9 deployment-preparation commit includes:

- Two cleaned CSVs in `Data/processed/`.
- Five analytics CSVs in `Data/analytical/`.
- The saved model/preprocessing artifacts under
  `Data/processed/model_artifacts/`.

The required local runtime set, including the complete model-artifact
directory, totals 16,951,695 bytes. Raw input CSVs are not required by the
runtime dashboard and remain excluded from GitHub.

## Local validation evidence

- The project test suite passed **28 tests** in the Phase 9 local run (35.20s),
  including AppTest for the eight analytics pages and prediction page.
- Whole-project Python compilation and `pip check` passed in the Phase 9 run.
- The saved Random Forest bundle loads locally. The model was generated in
  Python 3.14.5 with scikit-learn 1.10.0 and joblib 1.6.0.
- Source paths use the exact `Data`, `processed`, `analytical`, and
  `model_artifacts` capitalization expected by the GitHub tree on Linux.
- `render.yaml` was manually reviewed against Render's Blueprint and Python
  version documentation. It has not been checked by Render's Blueprint
  validator.
- This is local evidence only. No Render build or hosted Streamlit page has
  been tested.

## Required tests after manual setup

Once runtime files are committed, a Render service is deployed, and its status
is **Live**, verify:

1. The build completes with dependencies installed from `requirements.txt`.
2. The service responds successfully at its `onrender.com` URL.
3. IPL Overview renders KPIs, filters, charts, and its CSV download.
4. Batting, Bowling, Team, Season, Venue, and Match Insights pages render.
5. Player Comparison loads player data, selectors, charts, and downloads.
6. Match Winner Prediction loads the saved bundle and returns an estimate.
7. The service logs show no missing-file, import, or model-deserialization
   errors.

Until then, pages, filters, downloads, model loading, and HTTP behavior have
not been tested on Render.

## Blockers and limitations

- User must authenticate through Render's official GitHub sign-in flow and
  authorize access to the repository.
- Runtime data/model upload was approved and is included in the deployment
  preparation; the original raw CSVs remain excluded.
- Render Blueprint validation, build logs, runtime logs, live URL, and live
  tests are pending.
