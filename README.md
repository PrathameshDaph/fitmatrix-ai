# FITMATRIX AI

Local-first fitness and wellness project combining a Flask app, SQLite records, explainable exercise-category ML, and deterministic discrete mathematics checks. Recommendations are general activity ideas, not medical advice. Model training uses a small synthetic demo dataset; its scores are not clinical validation. Calorie/food references are approximate, and wearable activity is manual unless a future adapter is connected.

## Requirements

- Python 3.11 or later (verified with Python 3.13)
- pip

## Install and run

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m app.ml_engine.model_training
python run.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). Create an account to use the personalized workspace. The default database is `instance/fitmatrix.db` and is persistent. Set `SECRET_KEY` and optionally `DATABASE_URL` in the environment for local configuration. `.env.example` documents these values; the project does not load `.env` automatically.

## Tests

```powershell
python -m pytest -v
```

## Main features

- Account registration/login with password hashing and CSRF protection.
- User preferences, workout generator, exercise library, workout logging, and favorites.
- Timestamped, per-account height and weight history for adults; the dashboard uses only that account's entries and sets no targets.
- Food reference database, allergy/preference filtering, and meal log.
- User-specific meal-distribution and activity charts, manual activity logging, and profile-based roadmap milestones.
- Trained DecisionTreeClassifier plus rule-based fallback and explanation.
- Six working discrete mathematics modules and a centralized validation engine.

For accounts under 18, the app keeps the dashboard activity-focused and does not display weight trends or calculate calorie estimates. Adult workout calorie values are approximate MET-based estimates stored with the workout log; they are not device measurements.

## Project layout

See `docs/project_report.md`, `docs/algorithms.md`, `docs/mathematical_proofs.md`, and `docs/api_documentation.md`. Database initialization and starter catalog seeding run through the app factory. Existing data is preserved by `create_all()`; no migration framework is used in this starter build.

## Deploying via GitHub (Render)

This repository includes `render.yaml`, `Procfile`, and `.github/workflows/ci.yml` for deploying the Flask app from GitHub to Render:

1. Push the repository to GitHub (GitHub Actions runs `model_training` and `pytest` automatically on `main`).
2. In Render, choose **New + -> Blueprint** (or **New + -> Web Service**) and connect your GitHub repository.
3. Render uses `buildCommand: pip install -r requirements.txt && python -m app.ml_engine.model_training` and `startCommand: gunicorn run:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`, and automatically generates `SECRET_KEY`.

> Note: Render's free tier uses an ephemeral filesystem, so the default SQLite database (`instance/fitmatrix.db`) resets when the service restarts or redeploys. Set `DATABASE_URL` to a managed database (or attach a Render persistent disk on a paid plan) if you need persistent cloud storage.
