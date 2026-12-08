# FITMATRIX AI — Project Report

## Abstract

FITMATRIX AI is a local-first fitness and wellness application combining account-specific activity records, an exercise library, a meal journal, flexible roadmaps, a small categorical ML model, and a deterministic validation engine. The defining engineering idea is that model suggestions remain advisory: a separate constraint layer checks eligibility before presenting a workout or exercise recommendation.

## Objectives and scope

- Build a responsive Flask application with a persistent SQLite database.
- Store profile, exercise, workout, food, activity, roadmap, and validation data with user ownership.
- Implement six discrete mathematics units as reusable Python modules.
- Train an explainable DecisionTreeClassifier on a clearly synthetic demonstration dataset.
- Avoid paid APIs, medical diagnosis, exact calorie claims, and fake wearable readings.

## Architecture

The Flask application factory initializes SQLAlchemy, Flask-Login, and CSRF protection. Models are in `app/models`, page and JSON endpoints are in `app/routes`, domain logic is in `app/services`, and mathematical algorithms are isolated in `app/mathematics`. The browser uses server-rendered Jinja templates, responsive CSS, and Chart.js. Data is stored under `instance/fitmatrix.db` by default and survives process restarts.

## AI and validation

The training pipeline uses train/test separation, fixed seed 42, one-hot categorical encoding, and a depth-limited decision tree. Training reports accuracy, macro precision/recall, class distribution, and confusion matrix. Input categories not seen at training are handled by `OneHotEncoder(handle_unknown="ignore")`. The exercise dataset is synthetic and intentionally small; measured test scores are educational demonstrations and are not evidence of real-world fitness efficacy. A rule-based category fallback works when the saved model is absent.

The central exercise validator checks equipment, difficulty, and duration. Results include passed and failed conditions, explanation, and a UTC timestamp. A failed validation prevents the recommendation from being presented. These checks guarantee only that listed software constraints were evaluated; they do not guarantee health outcomes or eliminate all risk.

## Data and privacy

The application uses local SQLite and user-scoped queries. Passwords are stored as Werkzeug password hashes. CSRF protection is enabled. The default development secret should be replaced before deployment. There is no live device integration; users can enter manual values, which are not represented as a connected band or measured data.

Adult profile height/weight changes are saved as timestamped per-user snapshots. Meal and activity visualizations use that account's own logs. Workout energy values, when available for adult accounts, use a documented 4 MET approximation recorded at workout time. Accounts under 18 see activity-focused charts without weight trends or calorie estimates. Roadmap milestones incorporate goal, experience, equipment, available session duration, and a constraint-checked exercise category.

## Limitations and future development

Device APIs require platform-specific permissions and are represented by an adapter boundary only. Exercise and food samples are small educational reference catalogs. Food values vary by product and preparation. The application does not provide medical advice, individualized diet prescriptions, or a measured energy-expenditure model. Production use would need robust migrations, operational monitoring, deployment hardening, and a reviewed device integration.

## Run locally

See the root README for environment setup and commands. Run `python -m pytest -v` to execute the local test suite.
