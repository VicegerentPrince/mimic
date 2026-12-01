"""MIMIC instant model: TF-IDF + Logistic Regression on the combined multi-source dataset (served on the website)."""
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline

D = "data/combined/"
train = pd.concat([pd.read_parquet(D + "train.parquet"), pd.read_parquet(D + "val.parquet")])
evals = {
    "test": pd.read_parquet(D + "test.parquet"),
    "external": pd.read_parquet(D + "external_deepset.parquet"),
    "stress": pd.read_parquet(D + "stress.parquet"),
    "roman_urdu": pd.read_parquet(D + "roman_urdu.parquet"),
}
everyday = pd.read_parquet(D + "everyday.parquet")  # benign only

pipe = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=60000, sublinear_tf=True)),
    ("clf", LogisticRegression(C=4, max_iter=3000, class_weight="balanced")),
]).fit(train.text, train.label)

print("  ".join(f"{k} F1={f1_score(v.label, pipe.predict(v.text)):.3f}" for k, v in evals.items()))
print(f"everyday false-alarm rate={pipe.predict(everyday.text).mean():.3f}")
joblib.dump(pipe, "model/mimic_v2.joblib")
