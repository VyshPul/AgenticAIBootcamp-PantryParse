from pathlib import Path

from scripts.ingest import DEFAULT_CORPUS_DIR, ingest


def test_ingest_current_corpus(tmp_path: Path) -> None:
    db_path = tmp_path / "pantryparse.sqlite"

    summary = ingest(DEFAULT_CORPUS_DIR, db_path, reset=True)

    assert summary["recipe_files"] == 100
    assert summary["substitution_files"] == 51
    assert summary["canonical_ingredients"] >= 200
    assert summary["recipes"] == 100
    assert summary["substitutions"] == 51
    assert summary["recipe_ingredients"] == 702
    assert summary["substitution_options"] == 153
    assert summary["text_chunks"] == 453
    assert summary["vec_chunks"] == 453
