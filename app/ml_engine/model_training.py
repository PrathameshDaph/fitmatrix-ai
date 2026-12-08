from pathlib import Path
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix
from app.ml_engine.data_preprocessing import load_dataset, FEATURES, TARGET
from app.ml_engine.feature_engineering import build_pipeline

MODEL_PATH=Path(__file__).parent/"saved_models"/"exercise_model.joblib"
def train_model(path=None, output_path=MODEL_PATH):
    df=load_dataset(path); X=df[FEATURES]; y=df[TARGET]
    stratify=y if y.value_counts().min()>=2 else None
    X_train,X_test,y_train,y_test=train_test_split(X,y,test_size=.25,random_state=42,stratify=stratify)
    model=build_pipeline(); model.fit(X_train,y_train); pred=model.predict(X_test)
    metrics={"dataset_size":len(df),"class_distribution":y.value_counts().to_dict(),"accuracy":float(accuracy_score(y_test,pred)),"precision_macro":float(precision_score(y_test,pred,average="macro",zero_division=0)),"recall_macro":float(recall_score(y_test,pred,average="macro",zero_division=0)),"confusion_matrix":confusion_matrix(y_test,pred,labels=sorted(y.unique())).tolist(),"labels":sorted(y.unique()),"synthetic_data":True}
    output_path=Path(output_path); output_path.parent.mkdir(parents=True,exist_ok=True); joblib.dump({"model":model,"features":FEATURES,"metrics":metrics},output_path)
    return metrics

if __name__ == "__main__":
    import json
    print(json.dumps(train_model(),indent=2))
