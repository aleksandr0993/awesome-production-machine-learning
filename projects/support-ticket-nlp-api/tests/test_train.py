from pathlib import Path

from generate import generate_tickets
from train import train_model


def test_training_is_deterministic_and_useful(tmp_path: Path):
    tickets = generate_tickets(n_per_label=80, seed=11)
    first = train_model(tickets=tickets, seed=11, model_dir=tmp_path / "a")
    second = train_model(tickets=tickets, seed=11, model_dir=tmp_path / "b")
    assert first["macro_f1"] == second["macro_f1"]
    assert first["macro_f1"] >= 0.75
    assert (tmp_path / "a" / "model.joblib").exists()
