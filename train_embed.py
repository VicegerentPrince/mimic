"""MIMIC v3: MiniLM sentence embeddings (pre-trained transformer) + Logistic Regression."""
import time

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from transformers import AutoModel, AutoTokenizer

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
D = "data/combined/"
torch.set_num_threads(12)
tok = AutoTokenizer.from_pretrained(MODEL)
enc = AutoModel.from_pretrained(MODEL).eval()


@torch.no_grad()
def embed(texts, batch=128):
    out = []
    for i in range(0, len(texts), batch):
        b = tok(list(texts[i:i + batch]), padding=True, truncation=True, max_length=128, return_tensors="pt")
        h = enc(**b).last_hidden_state
        m = b["attention_mask"].unsqueeze(-1).float()
        v = (h * m).sum(1) / m.sum(1)
        out.append(torch.nn.functional.normalize(v, dim=1).numpy())
    return np.vstack(out)


train = pd.concat([pd.read_parquet(D + "train.parquet"), pd.read_parquet(D + "val.parquet")])
evals = {n: pd.read_parquet(D + f + ".parquet") for n, f in
         [("test", "test"), ("external", "external_deepset"), ("stress", "stress"), ("roman_urdu", "roman_urdu")]}

t = time.time()
X = embed(train.text.tolist())
E = {n: embed(v.text.tolist()) for n, v in evals.items()}
print(f"embedded in {time.time() - t:.0f}s")
np.savez_compressed("model/embeddings.npz", X=X, y=train.label.values, **{f"E_{n}": e for n, e in E.items()})

tfidf = joblib.load("model/mimic_v2.joblib")
for C in [1, 4, 16]:
    clf = LogisticRegression(C=C, max_iter=3000, class_weight="balanced").fit(X, train.label)
    row = {n: f1_score(v.label, clf.predict(E[n])) for n, v in evals.items()}
    ens = {n: f1_score(v.label, (clf.predict_proba(E[n])[:, 1] + tfidf.predict_proba(v.text)[:, 1]) / 2 >= 0.5) for n, v in evals.items()}
    print(f"C={C} embed: " + " ".join(f"{k}={x:.3f}" for k, x in row.items()))
    print(f"C={C} ensemble: " + " ".join(f"{k}={x:.3f}" for k, x in ens.items()))
    joblib.dump(clf, f"model/embed_lr_C{C}.joblib")
