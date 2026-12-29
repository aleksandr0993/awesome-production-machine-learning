import pytest

from generate import LABELS, generate_tickets
from preprocess import MAX_TEXT_LENGTH, normalize_text


def test_normalize_text_lowercases_and_strips_punctuation():
    assert normalize_text("  Invoice #12, please! ") == "invoice 12 please"


def test_normalize_text_rejects_empty_and_too_long():
    with pytest.raises(ValueError, match="empty"):
        normalize_text("   ")
    with pytest.raises(ValueError, match="exceeds"):
        normalize_text("a" * (MAX_TEXT_LENGTH + 1))


def test_generator_covers_label_set():
    frame = generate_tickets(n_per_label=12, seed=11)
    assert set(frame["label"]) == set(LABELS)
    again = generate_tickets(n_per_label=12, seed=11)
    assert frame["text"].tolist() == again["text"].tolist()
