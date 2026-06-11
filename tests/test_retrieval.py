from pathlib import Path

from app.retrieval import find_exact_substitutions, find_recipe_matches
from scripts.ingest import DEFAULT_CORPUS_DIR, ingest


def build_test_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "pantryparse.sqlite"
    ingest(DEFAULT_CORPUS_DIR, db_path, reset=True, skip_embeddings=True)
    return db_path


def test_find_recipe_matches_normalizes_aliases(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    matches = find_recipe_matches(
        db_path,
        [
            "flour",
            "sugar",
            "butter",
            "eggs",
            "milk",
            "vanilla",
            "baking powder",
            "salt",
        ],
    )

    assert matches[0].id == "vanilla_cake_basic"
    assert matches[0].can_make is True
    assert matches[0].missing_ingredients == []


def test_find_recipe_matches_reports_missing_substitutable_ingredients(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    matches = find_recipe_matches(
        db_path,
        [
            "flour",
            "sugar",
            "butter",
            "milk",
            "vanilla",
            "baking powder",
            "salt",
        ],
    )
    vanilla = next(match for match in matches if match.id == "vanilla_cake_basic")

    assert "egg" in vanilla.missing_ingredients
    assert "egg" in vanilla.substitutable_missing_ingredients
    assert vanilla.can_make_with_substitutions is True


def test_find_recipe_matches_uses_main_ingredient_aliases(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    matches = find_recipe_matches(db_path, ["chana", "tomato"])

    assert matches[0].id == "chana_masala"
    assert "chickpeas" in matches[0].matched_ingredients
    assert "tomato" in matches[0].matched_ingredients


def test_find_exact_substitutions(tmp_path: Path) -> None:
    db_path = build_test_db(tmp_path)

    substitutions = find_exact_substitutions(db_path, "eggs", context="baking")

    assert len(substitutions) >= 3
    assert substitutions[0]["substitute_name"] in {
        "unsweetened applesauce",
        "mashed banana",
        "plain yogurt",
    }
