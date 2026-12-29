from gate import decide_promotion


def test_first_model_is_promoted_when_above_floor():
    decision = decide_promotion(candidate_auc=0.81, production_auc=None)
    assert decision["promote"] is True


def test_weak_candidate_is_rejected():
    decision = decide_promotion(candidate_auc=0.61, production_auc=None)
    assert decision["promote"] is False


def test_candidate_needs_minimum_lift():
    rejected = decide_promotion(candidate_auc=0.812, production_auc=0.810)
    accepted = decide_promotion(candidate_auc=0.820, production_auc=0.810)
    assert rejected["promote"] is False
    assert accepted["promote"] is True


def test_non_finite_auc_is_rejected():
    first = decide_promotion(candidate_auc=float("nan"), production_auc=None)
    later = decide_promotion(candidate_auc=0.81, production_auc=float("nan"))
    assert first["promote"] is False
    assert later["promote"] is False
