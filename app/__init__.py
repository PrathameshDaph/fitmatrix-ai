from pathlib import Path
from flask import Flask, render_template
from sqlalchemy import inspect, text
from app.config import Config
from app.extensions import db, login_manager, csrf


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    from app import models  # noqa: F401
    from app.routes import bp
    app.register_blueprint(bp)
    with app.app_context():
        db.create_all()
        _ensure_sqlite_columns()
        seed_database()

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", code=404, message="That page could not be found."), 404

    @app.errorhandler(500)
    def server_error(_):
        db.session.rollback()
        return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500

    return app


def _sqlite_column_ddl(col):
    """Map a SQLAlchemy column to a safe SQLite ALTER TABLE ADD COLUMN clause."""
    type_name = col.type.__class__.__name__.upper()
    if "INT" in type_name:
        sql_type = "INTEGER"
    elif "FLOAT" in type_name or "NUMERIC" in type_name:
        sql_type = "REAL"
    elif "BOOL" in type_name:
        sql_type = "INTEGER"
    elif "DATETIME" in type_name:
        sql_type = "DATETIME"
    else:
        sql_type = "TEXT"

    default_clause = ""
    if col.default is not None and col.default.is_scalar:
        arg = col.default.arg
        if isinstance(arg, bool):
            default_clause = f" DEFAULT {1 if arg else 0}"
        elif isinstance(arg, (int, float)):
            default_clause = f" DEFAULT {arg}"
        elif isinstance(arg, str):
            escaped = arg.replace("'", "''")
            default_clause = f" DEFAULT '{escaped}'"
    return f"{sql_type}{default_clause}"


def _ensure_sqlite_columns():
    """Safely add newly introduced model columns to an existing SQLite database."""
    if db.engine.dialect.name != "sqlite":
        return
    inspector = inspect(db.engine)
    existing_tables = set(inspector.get_table_names())
    with db.engine.begin() as conn:
        for table in db.metadata.sorted_tables:
            if table.name not in existing_tables:
                continue
            existing_cols = {c["name"] for c in inspector.get_columns(table.name)}
            for col in table.columns:
                if col.name not in existing_cols:
                    ddl = _sqlite_column_ddl(col)
                    conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {ddl}'))


def seed_database():
    import csv
    from app.models import Exercise, FoodItem
    from app.config import BASE_DIR

    # Curated starter library: preserves original 8 names and adds balanced
    # warmup, main, and cooldown movements across equipment and difficulties.
    catalog = [
        ("Brisk walk", "Cardio", "legs", "beginner", "none", "endurance,general fitness,cardio", 20, "main", 1, "20 min", 30, 3.8),
        ("Easy cycling", "Cardio", "legs", "beginner", "none", "endurance,cardio", 25, "main", 1, "25 min", 30, 4.5),
        ("Gentle mobility flow", "Mobility", "whole body", "beginner", "mat", "mobility,flexibility,general fitness", 15, "warmup", 2, "60 sec", 20, 2.5),
        ("Bodyweight sit-to-stand", "Bodyweight", "legs", "beginner", "bodyweight", "strength,general fitness", 10, "main", 3, "10-12", 45, 3.5),
        ("Wall push-up", "Bodyweight", "upper body", "beginner", "bodyweight", "strength,general fitness", 10, "main", 3, "10-12", 45, 3.2),
        ("Dumbbell row", "Strength", "back", "intermediate", "dumbbell", "strength,general fitness", 15, "main", 3, "10-12", 60, 4.5),
        ("Resistance band press", "Strength", "upper body", "beginner", "band", "strength,general fitness", 12, "main", 3, "12-15", 45, 3.8),
        ("Standing stretch", "Mobility", "whole body", "beginner", "none", "mobility,flexibility,general fitness", 8, "cooldown", 2, "45 sec", 15, 2.2),
        ("Dynamic arm circles", "Mobility", "shoulders", "beginner", "none", "mobility,flexibility,general fitness,strength", 5, "warmup", 2, "30 sec", 15, 2.3),
        ("Marching in place", "Cardio", "legs", "beginner", "none", "cardio,endurance,general fitness", 6, "warmup", 2, "90 sec", 20, 3.3),
        ("Bodyweight squats", "Bodyweight", "legs", "beginner", "bodyweight", "strength,general fitness,endurance", 10, "main", 3, "12-15", 45, 4.8),
        ("Push-ups", "Bodyweight", "chest", "intermediate", "bodyweight", "strength,general fitness", 10, "main", 3, "8-12", 60, 5.0),
        ("Forearm plank", "Bodyweight", "core", "beginner", "mat", "strength,general fitness,mobility", 8, "main", 3, "30-45 sec", 45, 3.5),
        ("Alternating lunges", "Bodyweight", "legs", "intermediate", "bodyweight", "strength,endurance,general fitness", 12, "main", 3, "10 per leg", 60, 4.6),
        ("Dumbbell goblet squat", "Strength", "legs", "intermediate", "dumbbell", "strength,general fitness", 12, "main", 3, "10-12", 60, 5.2),
        ("Dumbbell overhead press", "Strength", "shoulders", "intermediate", "dumbbell", "strength", 12, "main", 3, "8-10", 60, 4.5),
        ("Barbell deadlift", "Strength", "posterior chain", "advanced", "barbell", "strength", 18, "main", 4, "5-8", 90, 6.0),
        ("Tempo running intervals", "Cardio", "legs", "intermediate", "none", "cardio,endurance", 20, "main", 4, "3 min", 60, 7.0),
        ("Band pull-aparts", "Strength", "upper back", "beginner", "band", "strength,mobility,general fitness", 8, "main", 3, "12-15", 30, 3.0),
        ("Guided breathing cooldown", "Mobility", "whole body", "beginner", "mat", "mobility,flexibility,general fitness,cardio", 5, "cooldown", 2, "60 sec", 15, 1.8),
    ]

    from app.services.exercise_catalog import FITPATH_EXERCISES
    fitpath_by_name = {item["name"].lower(): item for item in FITPATH_EXERCISES}

    existing_exercises = {e.name: e for e in Exercise.query.all()}
    for name, cat, muscle, diff, equip, tags, dur, phase, sets, reps, rest, met in catalog:
        fp = fitpath_by_name.get(name.lower(), {})
        if name not in existing_exercises:
            ex = Exercise(
                name=name, category=cat, muscle_group=muscle, difficulty=diff,
                equipment=equip, goal_tags=tags, duration_min=dur,
                phase=phase, default_sets=sets, default_reps=reps,
                rest_seconds=rest, met_value=met,
                benefit=fp.get("benefit", 6),
                impact=fp.get("impact", "low"),
                safety_tags=fp.get("safety_tags", ""),
                unit=fp.get("unit", "minutes" if cat == "Cardio" else "reps"),
                easier_ids=fp.get("easier_ids", ""),
                style=fp.get("style", "strength"),
                slug=fp.get("slug", name.lower().replace(" ", "-")),
            )
            db.session.add(ex)
            existing_exercises[name] = ex
        else:
            ex = existing_exercises[name]
            if not ex.phase or ex.phase == "main" and phase != "main":
                ex.phase = phase
            if not ex.default_reps:
                ex.default_reps = reps
            if not ex.met_value:
                ex.met_value = met
            if fp:
                ex.benefit = ex.benefit or fp.get("benefit", 6)
                ex.impact = ex.impact or fp.get("impact", "low")
                ex.safety_tags = ex.safety_tags or fp.get("safety_tags", "")
                ex.unit = fp.get("unit", ex.unit or "reps")
                ex.easier_ids = ex.easier_ids or fp.get("easier_ids", "")
                ex.style = fp.get("style", ex.style or "strength")
                ex.slug = ex.slug or fp.get("slug", "")

    existing_lower = {n.lower(): ex for n, ex in existing_exercises.items()}
    for item in FITPATH_EXERCISES:
        key = item["name"].lower()
        if key not in existing_lower:
            ex = Exercise(
                name=item["name"],
                category=item["category"],
                muscle_group=item["muscle_group"],
                difficulty=item["difficulty"],
                equipment=item["equipment"],
                goal_tags=item["goal_tags"],
                duration_min=item["duration_min"],
                phase=item["phase"],
                default_sets=item["default_sets"],
                default_reps=item["default_reps"],
                rest_seconds=item["rest_seconds"],
                met_value=item["met_value"],
                benefit=item["benefit"],
                impact=item["impact"],
                safety_tags=item["safety_tags"],
                unit=item["unit"],
                easier_ids=item["easier_ids"],
                style=item["style"],
                slug=item["slug"],
                instructions=item["instructions"],
            )
            db.session.add(ex)
            existing_lower[key] = ex
        else:
            ex = existing_lower[key]
            if not ex.slug:
                ex.slug = item["slug"]
            if not ex.benefit or ex.benefit == 5:
                ex.benefit = item["benefit"]
            if not ex.safety_tags and item["safety_tags"]:
                ex.safety_tags = item["safety_tags"]
            if not ex.easier_ids and item["easier_ids"]:
                ex.easier_ids = item["easier_ids"]
            if not ex.style or ex.style == "strength":
                ex.style = item["style"]
            if item["unit"]:
                ex.unit = item["unit"]

    existing_foods = {f.name for f in FoodItem.query.all()}
    with open(BASE_DIR / "datasets" / "food_nutrition.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["name"] not in existing_foods:
                db.session.add(FoodItem(
                    name=row["name"], serving=row["serving"],
                    energy_kcal=float(row["energy_kcal"]), protein_g=float(row["protein_g"]),
                    carbs_g=float(row["carbs_g"]), fat_g=float(row["fat_g"]),
                    category=row["category"], tags=row["tags"], allergens=row["allergens"],
                ))
    db.session.commit()
