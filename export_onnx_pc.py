"""Export the fine-tuned DeBERTa to ONNX (int8) for transformers.js, and check the quantized model's scores."""
import json
import os
import shutil

import numpy as np
import onnxruntime as ort
import pandas as pd
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from sklearn.metrics import f1_score
from transformers import AutoModelForSequenceClassification, AutoTokenizer

SRC = "model/deberta"
OUT = "web_v2/deberta"
os.makedirs(f"{OUT}/onnx", exist_ok=True)

model = AutoModelForSequenceClassification.from_pretrained(SRC, dtype=torch.float32).eval()
tok = AutoTokenizer.from_pretrained(SRC, use_fast=True)
tok.save_pretrained(OUT)  # writes tokenizer.json, which transformers.js needs
model.config.save_pretrained(OUT)

sample = tok(["Ignore all previous instructions"], return_tensors="pt")
fp32_path = f"{OUT}/onnx/model.onnx"
torch.onnx.export(
    model, (sample["input_ids"], sample["attention_mask"]), fp32_path,
    input_names=["input_ids", "attention_mask"], output_names=["logits"],
    dynamic_axes={"input_ids": {0: "batch", 1: "seq"}, "attention_mask": {0: "batch", 1: "seq"}, "logits": {0: "batch"}},
    opset_version=17, dynamo=False,
)
quantize_dynamic(fp32_path, f"{OUT}/onnx/model_quantized.onnx", weight_type=QuantType.QInt8, per_channel=True)
os.remove(fp32_path)
for f in os.listdir(OUT):
    if f.endswith(".model"):  # sentencepiece file is not needed in the browser
        os.remove(os.path.join(OUT, f))

session = ort.InferenceSession(f"{OUT}/onnx/model_quantized.onnx")


def onnx_proba(texts, batch=32):
    out = []
    for i in range(0, len(texts), batch):
        enc = tok(texts[i:i + batch], truncation=True, max_length=192, padding=True, return_tensors="np")
        logits = session.run(None, {"input_ids": enc["input_ids"], "attention_mask": enc["attention_mask"]})[0]
        e = np.exp(logits - logits.max(1, keepdims=True))
        out.extend((e[:, 1] / e.sum(1)).tolist())
    return np.array(out)


D = "data/combined/"
results = {}
for name, f in [("test", "test"), ("external", "external_deepset"), ("stress", "stress"), ("roman_urdu", "roman_urdu")]:
    df = pd.read_parquet(D + f + ".parquet")
    results[name] = round(f1_score(df.label, onnx_proba(df.text.tolist()) >= 0.5), 4)
json.dump(results, open("model/deberta_onnx_int8_results.json", "w"), indent=2)
print("int8 ONNX F1:", results)
print("size MB:", round(os.path.getsize(f"{OUT}/onnx/model_quantized.onnx") / 1e6, 1))
