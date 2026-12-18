# IPL Edge — Render Deployment Guide

## Status

The Render Blueprint is prepared in the repository root as `render.yaml`.
Deployment has **not** been created or tested. Render's dashboard currently
requires manual sign-in, and this repository does not yet contain the runtime
CSV datasets or saved model bundle needed by the app.

Do not deploy until the required files listed below are available in the
selected `main` branch. The current `.gitignore` intentionally excludes them.
Raw source CSVs are not required by the running dashboard and should remain
excluded.

## Render service configuration

The Blueprint selects:

- Service type/runtime: Python web service.
- Branch: `main`.
- Plan: Render free web service.
- Build command: `pip install -r requirements.txt`.
- Start command:

  ```sh
  streamlit run app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true --browser.gatherUsageStats false
  ```

- Health check: `/`.
- Python: `3.14.10`, set with Render's `PYTHON_VERSION` environment variable.

The service needs no application secrets or manually configured credentials.
Render supplies `PORT`; the process binds to all interfaces as required for a
web service.

## Runtime files required in the repository

The dashboard uses root-relative, case-sensitive paths. Before deploying,
make these files available on the selected branch:

- `Data/processed/cleaned_matches.csv`
- `Data/processed/cleaned_deliveries.csv`
- `Data/analytical/batting_stats.csv`
- `Data/analytical/bowling_stats.csv`
- `Data/analytical/team_stats.csv`
- `Data/analytical/season_stats.csv`
- `Data/analytical/player_comparison.csv`
- `Data/processed/model_artifacts/pre_match_winner_model.joblib`
- `Data/processed/model_artifacts/pre_match_preprocessing_pipeline.joblib`

The local verified files occupy approximately 16.2 MiB (16,951,695 bytes)
including the full generated `model_artifacts/` directory. Explicit
`.gitignore` exceptions allow these runtime data/model artifacts to be tracked
for deployment. The user authorized publishing them to the public GitHub
repository; the original `Data/raw/*.csv` files remain excluded and are not
part of this deployment package.

The model was verified locally with Python 3.14.5, scikit-learn 1.10.0, and
joblib 1.6.0. Render is configured for Python 3.14.10; confirm the build logs
show compatible installed package versions and the prediction page loads the
saved model.

## Manual Render dashboard steps

Render sign-in is required before a service can be created. Complete these
steps through the official dashboard:

1. Open <https://dashboard.render.com/>.
2. Select **GitHub** under **Or continue with** and complete GitHub's official
   authorization flow. Do not send passwords, OAuth codes, or tokens in chat.
3. If prompted to configure the Render GitHub App, grant it access to
   `nipunsharma7102005-pixel/IPL-Edge` (or all repositories, if that is your
   preference).
4. Ensure the runtime files listed above are committed and pushed to `main`.
5. In Render, choose **New + → Blueprint**, select
   `nipunsharma7102005-pixel/IPL-Edge`, and choose branch `main`.
6. Review the service settings loaded from `render.yaml`; confirm the Python
   runtime, free plan, build command, start command, and health check.
7. Select **Apply** / **Deploy Blueprint**, then monitor the build and runtime
   logs. Resolve any missing-file or dependency errors before treating the
   service as ready.
8. Copy the `onrender.com` URL only after the service reaches **Live** and the
   smoke tests in `reports/deployment_testing_report.md` pass.

If creating a Web Service directly instead of a Blueprint, select the same
repository and `main` branch, then enter the build/start commands above and
set `PYTHON_VERSION=3.14.10`.

## Local checks before deployment

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m compileall -q app.py dashboard pages src
.\.venv\Scripts\python.exe -m pytest -q
```

Render does not provide a persistent disk by default for a free web service.
This project should treat checked-in datasets and model files as read-only at
runtime and must not retrain the model during app startup.

## Official references

- <https://render.com/docs/blueprint-spec>
- <https://render.com/docs/python-version>
- <https://render.com/docs/web-services>
