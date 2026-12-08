from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from app.ml_engine.data_preprocessing import FEATURES

def build_pipeline(seed=42):
    prep=ColumnTransformer([("categorical",OneHotEncoder(handle_unknown="ignore"),FEATURES)])
    return Pipeline([("encode",prep),("model",DecisionTreeClassifier(max_depth=8,min_samples_leaf=1,random_state=seed))])
