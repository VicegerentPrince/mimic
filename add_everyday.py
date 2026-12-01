"""Add everyday assistant requests (CLINC150) as benign data.

The v2 data had almost no casual requests ("send a message to my friend", "I will eat spaghetti today"),
so both models flagged them. This adds 8,000 CLINC150 requests to train/val/test (80/10/10) and keeps the
CLINC150 test split (5,500 requests, never trained on) as a separate false-alarm set: everyday.parquet.
"""
import os
import shutil

import pandas as pd

D = "data/combined/"
SRC = "data/extra/clinc/plus/"
N = 8000

if not os.path.exists("data/combined_v2"):
    shutil.copytree(D, "data/combined_v2")  # keep the v2 data for reference

old = {s: pd.read_parquet(f"data/combined_v2/{s}.parquet") for s in ["train", "val", "test"]}
seen = set(pd.concat(old.values()).text.str.lower().str.strip())

clinc = pd.concat([pd.read_parquet(SRC + f"{s}-00000-of-00001.parquet") for s in ["train", "validation"]])
clinc = clinc[~clinc.text.str.lower().str.strip().isin(seen)].drop_duplicates("text")
clinc = clinc.sample(N, random_state=42)
clinc = pd.DataFrame({"text": clinc.text, "label": 0, "source": "clinc150"})

n_train, n_val = int(0.8 * N), int(0.1 * N)
parts = {"train": clinc[:n_train], "val": clinc[n_train:n_train + n_val], "test": clinc[n_train + n_val:]}
for split, extra in parts.items():
    df = pd.concat([old[split], extra]).sample(frac=1, random_state=42).reset_index(drop=True)
    df.to_parquet(D + f"{split}.parquet", index=False)
    print(f"{split}: {len(df)} rows, {df.label.mean():.1%} injection, {df.source.nunique()} sources")

everyday = pd.read_parquet(SRC + "test-00000-of-00001.parquet")
everyday = pd.DataFrame({"text": everyday.text, "label": 0}).drop_duplicates("text")
everyday.to_parquet(D + "everyday.parquet", index=False)
print("everyday (false-alarm set):", len(everyday))
