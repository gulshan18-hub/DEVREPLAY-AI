from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split

from app.services.intelligence import classify_error

TRAINING_DATA = [
    ("ModuleNotFoundError: No module named requests", "Dependency errors"),
    ("cannot find module express", "Dependency errors"),
    ("ImportError cannot import name helper", "Import errors"),
    ("ImportError attempted relative import beyond top-level package", "Import errors"),
    ("Module import failed because the symbol is unavailable", "Import errors"),
    ("unexpected token }", "Syntax errors"),
    ("SyntaxError invalid syntax", "Syntax errors"),
    ("TypeError: expected str got int", "Type errors"),
    ("Type mismatch in TypeScript", "Type errors"),
    ("Out of memory heap limit", "Memory errors"),
    ("MemoryError unable to allocate", "Memory errors"),
    ("Missing required configuration value", "Configuration errors"),
    ("Environment variable not set", "Configuration errors"),
    ("Connection refused ECONNREFUSED", "Network errors"),
    ("DNS lookup timeout", "Network errors"),
    ("relation does not exist", "Database errors"),
    ("duplicate key violates constraint", "Database errors"),
    ("Permission denied EACCES", "Permission errors"),
    ("Forbidden resource access", "Permission errors"),
    ("Build failed compilation error", "Build errors"),
    ("Failed to compile module", "Build errors"),
    ("RuntimeError application crashed", "Runtime errors"),
    ("NullPointerException at service", "Runtime errors"),
]


@dataclass
class ClassificationResult:
    category: str
    score: float | None
    evidence: str
    method: str


class ErrorClassifier:
    def __init__(self) -> None:
        texts = [item[0] for item in TRAINING_DATA]
        labels = [item[1] for item in TRAINING_DATA]
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
        vectors = self.vectorizer.fit_transform(texts)
        self.model = LogisticRegression(max_iter=500)
        self.model.fit(vectors, labels)

    def classify(self, text: str, stack_trace: str | None = None) -> ClassificationResult:
        combined = f"{text}\n{stack_trace or ''}".strip()
        rule_category, evidence = classify_error(combined)
        vector = self.vectorizer.transform([combined])
        probabilities = self.model.predict_proba(vector)[0]
        index = probabilities.argmax()
        ml_category = self.model.classes_[index]
        ml_score = float(probabilities[index])

        if rule_category != "Unknown errors":
            return ClassificationResult(rule_category, None, evidence, "rules")
        if ml_score < 0.35:
            return ClassificationResult(
                "Unknown errors",
                ml_score,
                "No strong rule matched; the demonstration model score is below its unknown threshold.",
                "tfidf-logistic",
            )
        return ClassificationResult(
            ml_category,
            ml_score,
            f"Model matched features for {ml_category}; score is uncalibrated, not a probability.",
            "tfidf-logistic",
        )

    def retrieve_similar(self, query: str, records: list[dict], limit: int = 5) -> list[dict]:
        if not query.strip() or not records:
            return []
        texts = [query] + [str(item.get("error_text", "")) for item in records]
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, stop_words="english")
        try:
            matrix = vectorizer.fit_transform(texts)
        except ValueError:
            return []
        scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        query_terms = set(vectorizer.build_analyzer()(query))
        ranked = sorted(enumerate(scores), key=lambda item: item[1], reverse=True)
        results = []
        for index, score in ranked:
            if score <= 0:
                continue
            record = records[index]
            record_terms = set(vectorizer.build_analyzer()(str(record.get("error_text", ""))))
            results.append({
                "session_id": record["id"],
                "title": record["title"],
                "category": record["category"],
                "status": record["status"],
                "verified": record["verification_status"] == "verified",
                "similarity_score": round(float(score), 4),
                "shared_terms": sorted(query_terms & record_terms)[:8],
                "method": "tfidf-cosine",
            })
            if len(results) >= limit:
                break
        return results

    def explain_features(self, text: str) -> list[dict]:
        vector = self.vectorizer.transform([text])
        row = vector.tocsr()
        if row.nnz == 0:
            return []
        classification = self.classify(text)
        if classification.category not in self.model.classes_:
            return []
        class_index = list(self.model.classes_).index(classification.category)
        contributions = []
        for feature_index, value in zip(row.indices, row.data):
            feature = self.vectorizer.get_feature_names_out()[feature_index]
            contributions.append({
                "feature": feature,
                "contribution_score": round(float(value * self.model.coef_[class_index, feature_index]), 4),
                "supports_category": str(classification.category),
            })
        return sorted(
            contributions,
            key=lambda item: abs(item["contribution_score"]),
            reverse=True,
        )[:8]

    def evaluate(self) -> dict:
        texts = [item[0] for item in TRAINING_DATA]
        labels = [item[1] for item in TRAINING_DATA]
        train_text, test_text, train_labels, test_labels = train_test_split(
            texts, labels, test_size=0.25, random_state=42
        )
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
        train_vectors = vectorizer.fit_transform(train_text)
        test_vectors = vectorizer.transform(test_text)
        model = LogisticRegression(max_iter=500)
        model.fit(train_vectors, train_labels)
        predictions = model.predict(test_vectors)
        report = classification_report(test_labels, predictions, output_dict=True, zero_division=0)
        return {
            "test_samples": len(test_labels),
            "accuracy": report["accuracy"],
            "weighted_f1": report["weighted avg"]["f1-score"],
            "classification_report": report,
            "dataset_note": "Evaluation uses the built-in demonstration seed set, not a production benchmark.",
        }


classifier = ErrorClassifier()
