# AWS Reference Diagram Evaluation

This directory contains a local-only evaluation harness for AWS architecture
diagram understanding.

The manifest points at AWS-hosted reference diagrams, but the images themselves
are downloaded into `images/`, which is intentionally ignored by git. This keeps
the public repository from redistributing AWS-owned documentation images while
still making the test set reproducible.

## Download Diagrams

```bash
python3 scripts/download-eval-diagrams.py
```

## Run Local Evaluation

Use the same model for OCR and explanation:

```bash
python3 scripts/evaluate-diagrams.py
```

Use a dedicated OCR model and the app model for explanation:

```bash
python3 scripts/evaluate-diagrams.py \
  --ocr-model glm-ocr \
  --explain-model qwen3-vl:8b-instruct
```

Results are written to `results/`, which is also ignored by git.

The score is a lightweight service-name coverage check against expected AWS
labels for each diagram. It is not a full correctness proof, but it gives a
repeatable signal when comparing local vision/OCR models.

See `baseline.md` for the latest local comparison.
