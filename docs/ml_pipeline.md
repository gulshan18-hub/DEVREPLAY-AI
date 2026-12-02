# ML and debugging intelligence

## Current classifier

The backend combines deterministic error-pattern rules with a TF-IDF/Logistic Regression demonstration baseline. The built-in training examples are small and hand-curated to exercise the feature path. They are not a representative production dataset. The API evaluation endpoint uses a held-out split of this demonstration set; its metrics must not be presented as production accuracy.

Rule matches report evidence and no confidence score. TF-IDF output exposes an uncalibrated model score and applies an unknown threshold. Linear TF-IDF coefficient contributions are returned for local feature attribution. They are not SHAP values.

## Similar-error search

The current retrieval endpoint calculates TF-IDF cosine similarity against the caller's accessible session records and returns shared terms. It is lexical retrieval, not sentence-transformer semantic search and does not use pgvector.

## Root-cause ranking

Root-cause candidates come from category- and pattern-based heuristics. Scores are ranking hints, not probabilities. They should be checked against environment details, dependency metadata, and the actual stack trace.

## What production ML still requires

- Curated, consented, labeled real-world error data with train/validation/test separation.
- Reproducible model artifact versioning and monitoring.
- Calibrated scores and per-class precision/recall/F1/confusion-matrix evaluation on a representative holdout.
- An embedding model and vector persistence when semantic retrieval is enabled.
- Feature and drift monitoring before relying on suggestions operationally.
