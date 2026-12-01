"""Export the trained scikit-learn pipeline to model.json for the in-browser web app."""
import json

import joblib

pipe = joblib.load("model/mimic_v2.joblib")
tfidf, clf = pipe.named_steps["tfidf"], pipe.named_steps["clf"]

terms = [None] * len(tfidf.vocabulary_)
for term, i in tfidf.vocabulary_.items():
    terms[i] = term

model = {
    "terms": terms,
    "idf": [round(float(x), 5) for x in tfidf.idf_],
    "coef": [round(float(x), 5) for x in clf.coef_[0]],
    "intercept": float(clf.intercept_[0]),
}
with open("web_v2/model.json", "w") as f:
    json.dump(model, f, separators=(",", ":"))
print("Exported", len(terms), "features to web_v2/model.json")
