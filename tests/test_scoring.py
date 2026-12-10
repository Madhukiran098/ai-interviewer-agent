from app.services.scoring_service import calculate_score, WEIGHTS


def test_calculate_weighted_score():
    scores = {
        "relevance": 80,
        "knowledge_accuracy": 70,
        "examples_evidence": 60,
        "structure_clarity": 90,
        "problem_solving": 50,
    }
    assert calculate_score(scores) == 72.5


def test_weights_sum_to_one():
    assert round(sum(WEIGHTS.values()), 10) == 1.0

