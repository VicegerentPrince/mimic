"""Compare TF-IDF, int8 DeBERTa and their average on the four evaluation sets."""
import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
from sklearn.metrics import f1_score
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained("web_v2/deberta")
session = ort.InferenceSession("web_v2/deberta/onnx/model_quantized.onnx")
tfidf = joblib.load("model/mimic_v2.joblib")


def deberta_proba(texts, batch=32):
    out = []
    for i in range(0, len(texts), batch):
        enc = tok(texts[i:i + batch], truncation=True, max_length=192, padding=True, return_tensors="np")
        logits = session.run(None, {"input_ids": enc["input_ids"], "attention_mask": enc["attention_mask"]})[0]
        e = np.exp(logits - logits.max(1, keepdims=True))
        out.extend((e[:, 1] / e.sum(1)).tolist())
    return np.array(out)


D = "data/combined/"
for name, f in [("test", "test"), ("external", "external_deepset"), ("stress", "stress"), ("roman_urdu", "roman_urdu")]:
    df = pd.read_parquet(D + f + ".parquet")
    p_t, p_d = tfidf.predict_proba(df.text)[:, 1], deberta_proba(df.text.tolist())
    row = {"tfidf": f1_score(df.label, p_t >= .5), "deberta_int8": f1_score(df.label, p_d >= .5)}
    for w in (0.5, 0.7):
        row[f"avg w={w}"] = f1_score(df.label, (w * p_d + (1 - w) * p_t) >= .5)
    print(name, {k: round(v, 3) for k, v in row.items()})
