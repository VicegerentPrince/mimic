"""Train vs test scores for every model, to check for overfitting (v2 data)."""
import json
import numpy as np, pandas as pd, torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, f1_score

D = "data/combined_v2/"
tr, va, te = (pd.read_parquet(D + f"{s}.parquet") for s in ("train", "val", "test"))
ext = pd.read_parquet(D + "external_deepset.parquet")
trva = pd.concat([tr, va], ignore_index=True)
out = {}

def row(name, sets):
    out[name] = {k: {"acc": accuracy_score(y, p), "f1": f1_score(y, p)} for k, (y, p) in sets.items()}
    print(name, {k: round(v["acc"], 4) for k, v in out[name].items()}, flush=True)

classical = {
    "Logistic Regression": LogisticRegression(C=4, max_iter=2000, class_weight="balanced"),
    "Naive Bayes": MultinomialNB(alpha=0.1),
    "Linear SVM": LinearSVC(class_weight="balanced"),
    "Random Forest": RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=42),
    "k-NN": KNeighborsClassifier(n_neighbors=5, metric="cosine"),
    "Decision Tree": DecisionTreeClassifier(random_state=42),
}
for name, clf in classical.items():
    pipe = Pipeline([("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=2, max_features=60000, sublinear_tf=True)), ("clf", clf)])
    pipe.fit(trva.text, trva.label)
    row(name, {"train": (trva.label, pipe.predict(trva.text)), "test": (te.label, pipe.predict(te.text)),
               "unseen": (ext.label, pipe.predict(ext.text))})

c = np.load("model/embeddings_v2.npz")
lr = LogisticRegression(C=1, max_iter=2000).fit(c["X"], c["y"])
row("MiniLM + LR", {"train": (c["y"], lr.predict(c["X"])), "test": (te.label, lr.predict(c["E_test"])),
                    "unseen": (ext.label, lr.predict(c["E_external"]))})

from transformers import AutoModelForSequenceClassification, AutoTokenizer
tok = AutoTokenizer.from_pretrained("model/deberta_v2")
m = AutoModelForSequenceClassification.from_pretrained("model/deberta_v2", dtype=torch.float32).cuda().eval()
@torch.no_grad()
def pred(texts):
    res = []
    texts = list(texts)
    for i in range(0, len(texts), 64):
        b = tok(texts[i:i+64], truncation=True, max_length=192, padding=True, return_tensors="pt").to("cuda")
        with torch.autocast("cuda", dtype=torch.bfloat16):
            res.append(m(**b).logits.argmax(-1).cpu().numpy())
    return np.concatenate(res)
row("DeBERTa-v3-small", {"train": (tr.label, pred(tr.text)), "val": (va.label, pred(va.text)),
                         "test": (te.label, pred(te.text)), "unseen": (ext.label, pred(ext.text))})
json.dump(out, open("model/fit_check.json", "w"), indent=1)
print("done")
