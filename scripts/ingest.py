from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import sqlite_vec

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import clear_ingested_data, connect, initialize_schema


DEFAULT_CORPUS_DIR = ROOT / "corpus"
DEFAULT_DB_PATH = ROOT / "db" / "pantryparse.sqlite"
DEFAULT_EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_embedding_model(model_name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name, local_files_only=True)


def load_canonical_ingredients(connection, corpus_dir: Path) -> int:
    path = corpus_dir / "ingredients" / "canonical_ingredients.json"
    data = load_json(path)
    count = 0

    for item in data.get("ingredients", []):
        name = item["name"].strip().lower()
        connection.execute(
            "INSERT OR REPLACE INTO canonical_ingredients (name) VALUES (?)",
            (name,),
        )
        count += 1

        aliases = {alias.strip().lower() for alias in item.get("aliases", [])}
        aliases.add(name)
        for alias in sorted(aliases):
            connection.execute(
                """
                INSERT OR REPLACE INTO ingredient_aliases (alias, ingredient_name)
                VALUES (?, ?)
                """,
                (alias, name),
            )

    return count


def load_recipes(connection, corpus_dir: Path) -> int:
    count = 0
    for path in sorted((corpus_dir / "recipes").glob("*.json")):
        data = load_json(path)
        recipe_id = data["id"]

        connection.execute(
            """
            INSERT OR REPLACE INTO recipes (
              id, title, description, cuisine, meal_type, difficulty,
              total_time_minutes, source_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                recipe_id,
                data["title"],
                data.get("description"),
                data.get("cuisine"),
                data.get("meal_type"),
                data.get("difficulty"),
                data.get("total_time_minutes"),
                str(path.relative_to(ROOT)),
            ),
        )

        connection.execute("DELETE FROM recipe_ingredients WHERE recipe_id = ?", (recipe_id,))
        connection.execute("DELETE FROM recipe_steps WHERE recipe_id = ?", (recipe_id,))
        connection.execute("DELETE FROM recipe_tags WHERE recipe_id = ?", (recipe_id,))

        for position, ingredient in enumerate(data.get("ingredients", []), start=1):
            connection.execute(
                """
                INSERT INTO recipe_ingredients (
                  recipe_id, ingredient_name, raw_text, quantity, unit, optional, position
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    recipe_id,
                    ingredient["name"].strip().lower(),
                    ingredient["raw"],
                    ingredient.get("quantity"),
                    ingredient.get("unit"),
                    int(bool(ingredient.get("optional", False))),
                    position,
                ),
            )

        for step_number, instruction in enumerate(data.get("instructions", []), start=1):
            connection.execute(
                """
                INSERT INTO recipe_steps (recipe_id, step_number, instruction)
                VALUES (?, ?, ?)
                """,
                (recipe_id, step_number, instruction),
            )

        for tag in data.get("tags", []):
            connection.execute(
                "INSERT OR IGNORE INTO recipe_tags (recipe_id, tag) VALUES (?, ?)",
                (recipe_id, tag.strip().lower()),
            )

        count += 1

    return count


def load_substitutions(connection, corpus_dir: Path) -> int:
    count = 0
    for path in sorted((corpus_dir / "substitutions").glob("*.json")):
        data = load_json(path)
        substitution_id = data["id"]

        connection.execute(
            """
            INSERT OR REPLACE INTO substitutions (
              id, ingredient_name, context, source_path
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                substitution_id,
                data["ingredient"].strip().lower(),
                data["context"].strip().lower(),
                str(path.relative_to(ROOT)),
            ),
        )

        connection.execute(
            "DELETE FROM substitution_options WHERE substitution_id = ?",
            (substitution_id,),
        )

        for position, substitute in enumerate(data.get("substitutes", []), start=1):
            cursor = connection.execute(
                """
                INSERT INTO substitution_options (
                  substitution_id, substitute_name, ratio,
                  household_likelihood, notes, position
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    substitution_id,
                    substitute["name"].strip().lower(),
                    substitute.get("ratio"),
                    substitute.get("household_likelihood"),
                    substitute.get("notes"),
                    position,
                ),
            )
            option_id = cursor.lastrowid

            for value in substitute.get("best_for", []):
                connection.execute(
                    "INSERT INTO substitution_best_for (option_id, value) VALUES (?, ?)",
                    (option_id, value.strip().lower()),
                )

            for value in substitute.get("avoid_for", []):
                connection.execute(
                    "INSERT INTO substitution_avoid_for (option_id, value) VALUES (?, ?)",
                    (option_id, value.strip().lower()),
                )

        count += 1

    return count


def recipe_chunks(recipe: dict[str, Any], path: Path) -> list[dict[str, Any]]:
    recipe_id = recipe["id"]
    ingredient_names = [
        ingredient["name"].strip().lower()
        for ingredient in recipe.get("ingredients", [])
    ]
    ingredient_lines = [
        ingredient["raw"]
        for ingredient in recipe.get("ingredients", [])
    ]
    instructions = recipe.get("instructions", [])

    base_metadata = {
        "title": recipe["title"],
        "source_path": str(path.relative_to(ROOT)),
        "ingredient_names": ingredient_names,
        "cuisine": recipe.get("cuisine"),
        "meal_type": recipe.get("meal_type"),
        "difficulty": recipe.get("difficulty"),
        "tags": recipe.get("tags", []),
    }

    return [
        {
            "chunk_key": f"recipe:{recipe_id}:summary",
            "source_type": "recipe_json",
            "source_id": recipe_id,
            "recipe_id": recipe_id,
            "chunk_type": "recipe_summary",
            "chunk_text": (
                f"{recipe['title']}. {recipe.get('description', '')} "
                f"Cuisine: {recipe.get('cuisine', 'unknown')}. "
                f"Meal type: {recipe.get('meal_type', 'unknown')}. "
                f"Tags: {', '.join(recipe.get('tags', []))}."
            ),
            "metadata": base_metadata,
            "source_confidence": 0.95,
        },
        {
            "chunk_key": f"recipe:{recipe_id}:ingredients",
            "source_type": "recipe_json",
            "source_id": recipe_id,
            "recipe_id": recipe_id,
            "chunk_type": "recipe_ingredients",
            "chunk_text": (
                f"Ingredients for {recipe['title']}: "
                + "; ".join(ingredient_lines)
            ),
            "metadata": base_metadata,
            "source_confidence": 0.95,
        },
        {
            "chunk_key": f"recipe:{recipe_id}:instructions",
            "source_type": "recipe_json",
            "source_id": recipe_id,
            "recipe_id": recipe_id,
            "chunk_type": "recipe_instructions",
            "chunk_text": (
                f"Instructions for {recipe['title']}: "
                + " ".join(
                    f"Step {index}: {instruction}"
                    for index, instruction in enumerate(instructions, start=1)
                )
            ),
            "metadata": base_metadata,
            "source_confidence": 0.95,
        },
    ]


def substitution_chunks(substitution: dict[str, Any], path: Path) -> list[dict[str, Any]]:
    substitution_id = substitution["id"]
    ingredient_name = substitution["ingredient"].strip().lower()
    context = substitution["context"].strip().lower()
    chunks = []

    for position, option in enumerate(substitution.get("substitutes", []), start=1):
        substitute_name = option["name"].strip().lower()
        metadata = {
            "source_path": str(path.relative_to(ROOT)),
            "ingredient_name": ingredient_name,
            "context": context,
            "substitute_name": substitute_name,
            "household_likelihood": option.get("household_likelihood"),
            "best_for": option.get("best_for", []),
            "avoid_for": option.get("avoid_for", []),
        }
        chunks.append(
            {
                "chunk_key": f"substitution:{substitution_id}:option:{position}",
                "source_type": "substitution_json",
                "source_id": substitution_id,
                "recipe_id": None,
                "chunk_type": "substitution_option",
                "chunk_text": (
                    f"In {context}, substitute {ingredient_name} with {substitute_name}. "
                    f"Ratio: {option.get('ratio', 'not specified')}. "
                    f"Best for: {', '.join(option.get('best_for', []))}. "
                    f"Avoid for: {', '.join(option.get('avoid_for', []))}. "
                    f"Household likelihood: {option.get('household_likelihood', 'unknown')}. "
                    f"Notes: {option.get('notes', '')}"
                ),
                "metadata": metadata,
                "source_confidence": 0.95,
            }
        )

    return chunks


def build_chunks(corpus_dir: Path) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []

    for path in sorted((corpus_dir / "recipes").glob("*.json")):
        chunks.extend(recipe_chunks(load_json(path), path))

    for path in sorted((corpus_dir / "substitutions").glob("*.json")):
        chunks.extend(substitution_chunks(load_json(path), path))

    return chunks


def store_chunks(connection, chunks: list[dict[str, Any]]) -> list[int]:
    chunk_ids = []
    for chunk in chunks:
        cursor = connection.execute(
            """
            INSERT INTO text_chunks (
              chunk_key, source_type, source_id, recipe_id, chunk_type,
              chunk_text, metadata_json, source_confidence
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                chunk["chunk_key"],
                chunk["source_type"],
                chunk["source_id"],
                chunk["recipe_id"],
                chunk["chunk_type"],
                chunk["chunk_text"],
                json.dumps(chunk["metadata"], sort_keys=True),
                chunk["source_confidence"],
            ),
        )
        chunk_ids.append(cursor.lastrowid)

    return chunk_ids


def embed_chunks(
    connection,
    chunks: list[dict[str, Any]],
    chunk_ids: list[int],
    model_name: str,
) -> int:
    if not chunks:
        return 0

    model = load_embedding_model(model_name)
    texts = [chunk["chunk_text"] for chunk in chunks]
    embeddings = model.encode(texts, normalize_embeddings=True)

    for chunk_id, embedding in zip(chunk_ids, embeddings):
        connection.execute(
            "INSERT INTO vec_chunks(rowid, embedding) VALUES (?, ?)",
            (chunk_id, sqlite_vec.serialize_float32(embedding)),
        )

    return len(chunk_ids)


def load_chunks(
    connection,
    corpus_dir: Path,
    model_name: str,
    skip_embeddings: bool,
) -> dict[str, int]:
    chunks = build_chunks(corpus_dir)
    chunk_ids = store_chunks(connection, chunks)
    embedded = 0 if skip_embeddings else embed_chunks(connection, chunks, chunk_ids, model_name)
    return {
        "text_chunks_loaded": len(chunk_ids),
        "vec_chunks_loaded": embedded,
    }


def summarize(connection) -> dict[str, int]:
    tables = [
        "canonical_ingredients",
        "ingredient_aliases",
        "recipes",
        "recipe_ingredients",
        "recipe_steps",
        "recipe_tags",
        "substitutions",
        "substitution_options",
        "text_chunks",
        "vec_chunks",
    ]
    return {
        table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in tables
    }


def ingest(
    corpus_dir: Path,
    db_path: Path,
    reset: bool,
    model_name: str = DEFAULT_EMBEDDING_MODEL,
    skip_embeddings: bool = False,
) -> dict[str, int]:
    with connect(db_path) as connection:
        initialize_schema(connection)
        if reset:
            clear_ingested_data(connection)

        loaded = {
            "canonical_files": load_canonical_ingredients(connection, corpus_dir),
            "recipe_files": load_recipes(connection, corpus_dir),
            "substitution_files": load_substitutions(connection, corpus_dir),
        }
        loaded.update(load_chunks(connection, corpus_dir, model_name, skip_embeddings))
        loaded.update(summarize(connection))
        return loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest PantryParse corpus JSON into SQLite.")
    parser.add_argument("--corpus-dir", type=Path, default=DEFAULT_CORPUS_DIR)
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--embedding-model", default=DEFAULT_EMBEDDING_MODEL)
    parser.add_argument(
        "--skip-embeddings",
        action="store_true",
        help="Create text chunks but skip embedding generation and vec_chunks loading.",
    )
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="Do not clear existing ingested rows before loading.",
    )
    args = parser.parse_args()

    summary = ingest(
        args.corpus_dir,
        args.db_path,
        reset=not args.no_reset,
        model_name=args.embedding_model,
        skip_embeddings=args.skip_embeddings,
    )
    print(f"Ingested corpus into {args.db_path}")
    for key, value in summary.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
