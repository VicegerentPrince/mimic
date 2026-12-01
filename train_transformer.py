"""MIMIC: fine-tune DeBERTa-v3 on the combined multi-source dataset (GPU)."""
import json
import time

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

MODEL_NAME = "microsoft/deberta-v3-small"
MAX_LEN, BATCH_SIZE, EPOCHS, LR = 192, 16, 3, 2e-5
D = "data/combined/"
OUT = "model/deberta"
torch.manual_seed(42)
torch.backends.cuda.matmul.allow_tf32 = True
torch.backends.cudnn.allow_tf32 = True
device = "cuda" if torch.cuda.is_available() else "cpu"
print("Device:", device, torch.cuda.get_device_name(0) if device == "cuda" else "")

train = pd.read_parquet(D + "train.parquet")
val = pd.read_parquet(D + "val.parquet")
evals = {
    "test": pd.read_parquet(D + "test.parquet"),
    "external": pd.read_parquet(D + "external_deepset.parquet"),
    "stress": pd.read_parquet(D + "stress.parquet"),
    "roman_urdu": pd.read_parquet(D + "roman_urdu.parquet"),
    "everyday": pd.read_parquet(D + "everyday.parquet"),  # benign only: we report its false-alarm rate
}

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
# float32 master weights: transformers 5 loads this checkpoint as float16, which makes AdamW produce NaN
model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=2, dtype=torch.float32).to(device)


class TextDataset(Dataset):
    def __init__(self, df):
        self.texts, self.labels = df.text.tolist(), df.label.tolist()

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, i):
        return self.texts[i], self.labels[i]


def collate(batch):
    texts, labels = zip(*batch)
    enc = tokenizer(list(texts), truncation=True, max_length=MAX_LEN, padding=True, return_tensors="pt")
    enc["labels"] = torch.tensor(labels)
    return enc


@torch.no_grad()
def predict_proba(df):
    model.eval()
    probs = []
    for batch in DataLoader(TextDataset(df), batch_size=64, collate_fn=collate):
        batch = {k: v.to(device) for k, v in batch.items() if k != "labels"}
        with torch.autocast(device, dtype=torch.bfloat16, enabled=device == "cuda"):
            logits = model(**batch).logits
        probs.extend(torch.softmax(logits.float(), dim=1)[:, 1].cpu().tolist())
    return np.array(probs)


def scores(df, p):
    y, pred = df.label.values, (p >= 0.5).astype(int)
    return {"accuracy": accuracy_score(y, pred), "precision": precision_score(y, pred, zero_division=0),
            "recall": recall_score(y, pred, zero_division=0), "f1": f1_score(y, pred, zero_division=0),
            "false_alarm_rate": float(pred[y == 0].mean())}


loader = DataLoader(TextDataset(train), batch_size=BATCH_SIZE, shuffle=True, collate_fn=collate)
optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
scheduler = get_linear_schedule_with_warmup(optimizer, int(0.06 * len(loader) * EPOCHS), len(loader) * EPOCHS)

best_f1, start = 0, time.time()
for epoch in range(EPOCHS):
    model.train()
    total = 0
    for step, batch in enumerate(loader):
        batch = {k: v.to(device) for k, v in batch.items()}
        with torch.autocast(device, dtype=torch.bfloat16, enabled=device == "cuda"):
            loss = model(**batch).loss
        if not torch.isfinite(loss):
            optimizer.zero_grad()
            continue
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        optimizer.zero_grad()
        total += loss.item()
        if step % 200 == 0:
            print(f"epoch {epoch + 1} step {step}/{len(loader)} loss {loss.item():.4f}", flush=True)
    val_f1 = scores(val, predict_proba(val))["f1"]
    print(f"Epoch {epoch + 1}: train loss {total / len(loader):.4f}  val F1 {val_f1:.4f}", flush=True)
    if val_f1 > best_f1:
        best_f1 = val_f1
        model.save_pretrained(OUT)
        tokenizer.save_pretrained(OUT)

model = AutoModelForSequenceClassification.from_pretrained(OUT, dtype=torch.float32).to(device)
results = {name: scores(df, predict_proba(df)) for name, df in evals.items()}
results["train_minutes"] = round((time.time() - start) / 60, 1)
json.dump(results, open("model/deberta_results.json", "w"), indent=2)
for name, r in results.items():
    print(name, r)
