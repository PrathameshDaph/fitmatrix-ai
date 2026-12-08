from pathlib import Path
import joblib
import pandas as pd
from app.ml_engine.model_training import MODEL_PATH
from app.ml_engine.data_preprocessing import FEATURES
from app.mathematics.tree_algorithms import extract_sklearn_decision_path


def predict_category(values, model_path=MODEL_PATH):
    if set(values) != set(FEATURES):
        raise ValueError(f"Expected fields: {', '.join(FEATURES)}")
    path = Path(model_path)
    if not path.exists():
        return {"category": None, "available": False, "reason": "Model file is not trained yet.", "decision_path": []}
    try:
        bundle = joblib.load(path)
        sample = pd.DataFrame([{k: str(values[k]).lower() for k in FEATURES}])
        model = bundle["model"]
        category = model.predict(sample)[0]
        proba_map = {}
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(sample)[0]
            classes = list(model.named_steps["model"].classes_)
            proba_map = {str(c): round(float(p), 3) for c, p in zip(classes, probs)}
        tree_path = extract_sklearn_decision_path(bundle, values)
        return {
            "category": str(category),
            "available": True,
            "metrics": bundle.get("metrics", {}),
            "probabilities": proba_map,
            "decision_path": tree_path,
        }
    except Exception as exc:
        return {"category": None, "available": False, "reason": f"Fallback active ({exc}).", "decision_path": []}
