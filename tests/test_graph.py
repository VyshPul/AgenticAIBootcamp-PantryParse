from pathlib import Path

from app.graph import answer_query
from scripts.ingest import DEFAULT_CORPUS_DIR, ingest


def build_test_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "pantryparse.sqlite"
    ingest(DEFAULT_CORPUS_DIR, db_path, reset=True)
    return db_path


def test_graph_answers_recipe_search(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    state = answer_query(
        "What can I make with flour, sugar, butter, eggs, milk, vanilla, baking powder, salt?",
        db_path=db_path,
    )

    assert state["intent"] == "recipe_search"
    assert "Basic Vanilla Cake" in state["answer"]
    assert "you can make this" in state["answer"]


def test_graph_answers_substitution_search(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    state = answer_query("What can I use instead of eggs in cake?", db_path=db_path)

    assert state["intent"] == "substitution_search"
    assert "Good substitutes for egg" in state["answer"]
    assert "plain yogurt" in state["answer"] or "unsweetened applesauce" in state["answer"]


def test_graph_answers_missing_bell_pepper_for_recipe(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    state = answer_query(
        "I dont have bell pepper to make breakfast scramble. How can i make it.",
        db_path=db_path,
    )

    assert state["intent"] == "substitution_search"
    assert state["missing_ingredient"] == "bell pepper"
    assert "Good substitutes for bell pepper" in state["answer"]
    assert "zucchini" in state["answer"] or "mushrooms" in state["answer"]


def test_graph_answers_instead_of_bell_pepper_in_recipe(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    state = answer_query(
        "What can I use instead of bell pepper in breakfast scramble?",
        db_path=db_path,
    )

    assert state["intent"] == "substitution_search"
    assert state["missing_ingredient"] == "bell pepper"
    assert "Good substitutes for bell pepper" in state["answer"]


def test_graph_answers_single_ingredient_recipe_search(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    state = answer_query("Potato", db_path=db_path)

    assert state["intent"] == "recipe_search"
    assert state["ingredients"] == ["potato"]
    assert "Breakfast Scramble" in state["answer"]


def test_graph_answers_loose_ingredient_recipe_search(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    state = answer_query("Potato what can I make", db_path=db_path)

    assert state["intent"] == "recipe_search"
    assert state["ingredients"] == ["potato"]
    assert "Breakfast Scramble" in state["answer"]
