WEIGHTS = {
    "relevance": 0.25,
    "knowledge_accuracy": 0.25,
    "examples_evidence": 0.20,
    "structure_clarity": 0.20,
    "problem_solving": 0.10,
}


def calculate_score(category_scores: dict[str, float]) -> float:
    return round(
        sum(float(category_scores[key]) * weight for key, weight in WEIGHTS.items()),
        1,
    )


def aggregate_categories(question_scores: list[dict]) -> dict[str, float]:
    if not question_scores:
        return {key: 0.0 for key in WEIGHTS}
    return {
        key: round(sum(float(item["category_scores"][key]) for item in question_scores) / len(question_scores), 1)
        for key in WEIGHTS
    }
