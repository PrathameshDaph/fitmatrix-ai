def test_training_and_prediction(tmp_path):
    from app.ml_engine.model_training import train_model
    from app.ml_engine.prediction import predict_category
    from pathlib import Path
    dataset=Path(__file__).resolve().parents[1]/"datasets"/"exercise_dataset.csv"; model=tmp_path/"model.joblib"
    metrics=train_model(dataset,model); assert metrics["dataset_size"]>0 and 0<=metrics["accuracy"]<=1
    result=predict_category({"goal":"strength","experience":"beginner","equipment":"bodyweight","activity":"strength","duration":"20"},model)
    assert result["available"] and result["category"]
