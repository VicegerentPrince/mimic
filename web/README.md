---
title: MIMIC
emoji: 🐙
colorFrom: green
colorTo: yellow
sdk: static
app_file: index.html
pinned: false
short_description: Detects prompt injections in LLM app messages
---

# MIMIC: Prompt Injection Detector

*Not everything that looks familiar is trustworthy.*

MIMIC classifies a message sent to an LLM app as a **prompt injection / jailbreak** or **genuine**.

- **Dataset:** xTRam1/safe-guard-prompt-injection (10k prompts), with deepset/prompt-injections as an external test set
- **Model:** TF-IDF (word uni+bi-grams) + Logistic Regression (test F1 = 0.99), chosen after comparing six classical
  algorithms (Logistic Regression, Naive Bayes, Linear SVM, Random Forest, k-NN, Decision Tree)
- **Deployment:** the trained scikit-learn model is exported to `model.json`, and TF-IDF and the logistic score
  are computed in the browser with the exact same maths, so predictions match scikit-learn exactly.
