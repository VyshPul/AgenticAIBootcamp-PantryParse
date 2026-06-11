from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import sqlite_vec

from app.db import connect
from scripts.ingest import DEFAULT_EMBEDDING_MODEL, load_embedding_model


HOUSEHOLD_SCORE = {
    "high": 3,
    "medium": 2,
    "low": 1,
}


@dataclass(frozen=True)
class RecipeMatch:
    id: str
    title: str
    matched_ingredients: list[str]
    missing_ingredients: list[str]
    substitutable_missing_ingredients: list[str]
    required_ingredient_count: int
    match_score: float
    can_make: bool
    can_make_with_substitutions: bool


def list_recipes(
    db_path: Path,
    cuisine: str | None = None,
    cooking_type: str | None = None,
) -> list[dict]:
    cuisine_filter = cuisine.strip().lower() if cuisine else None
    cooking_filter = cooking_type.strip().lower() if cooking_type else None

    with connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT
              recipes.id,
              recipes.title,
              recipes.description,
              recipes.cuisine,
              recipes.meal_type,
              recipes.difficulty,
              recipes.total_time_minutes,
              GROUP_CONCAT(recipe_tags.tag, ',') AS tags
            FROM recipes
            LEFT JOIN recipe_tags ON recipe_tags.recipe_id = recipes.id
            GROUP BY recipes.id
            ORDER BY recipes.title
            """
        ).fetchall()

    recipes = []
    for row in rows:
        tags = sorted(filter(None, (row["tags"] or "").split(",")))
        recipe = dict(row)
        recipe["tags"] = tags
        recipe.pop("tags", None)
        recipe["tags"] = tags

        if cuisine_filter:
            cuisine_value = (row["cuisine"] or "").lower()
            cuisine_matches = cuisine_value == cuisine_filter
            if cuisine_filter == "continental":
                cuisine_matches = cuisine_value in {"american", "continental", "european"}
            if not cuisine_matches:
                continue

        if cooking_filter and cooking_filter not in tags:
            continue

        recipes.append(recipe)

    return recipes


def list_ingredients(db_path: Path) -> list[str]:
    with connect(db_path) as connection:
        rows = connection.execute(
            "SELECT name FROM canonical_ingredients ORDER BY name"
        ).fetchall()
    return [row["name"] for row in rows]


def list_cuisines(db_path: Path) -> list[str]:
    with connect(db_path) as connection:
        rows = connection.execute(
            "SELECT DISTINCT cuisine FROM recipes WHERE cuisine IS NOT NULL ORDER BY cuisine"
        ).fetchall()
    return [row["cuisine"] for row in rows]


def get_recipe_detail(db_path: Path, recipe_id: str) -> dict | None:
    with connect(db_path) as connection:
        recipe = connection.execute(
            """
            SELECT
              id, title, description, cuisine, meal_type, difficulty,
              total_time_minutes, source_path
            FROM recipes
            WHERE id = ?
            """,
            (recipe_id,),
        ).fetchone()
        if recipe is None:
            return None

        ingredients = connection.execute(
            """
            SELECT raw_text, ingredient_name, quantity, unit, optional, position
            FROM recipe_ingredients
            WHERE recipe_id = ?
            ORDER BY position
            """,
            (recipe_id,),
        ).fetchall()
        steps = connection.execute(
            """
            SELECT step_number, instruction
            FROM recipe_steps
            WHERE recipe_id = ?
            ORDER BY step_number
            """,
            (recipe_id,),
        ).fetchall()
        tags = connection.execute(
            """
            SELECT tag
            FROM recipe_tags
            WHERE recipe_id = ?
            ORDER BY tag
            """,
            (recipe_id,),
        ).fetchall()

    detail = dict(recipe)
    detail["ingredients"] = [dict(row) for row in ingredients]
    detail["instructions"] = [dict(row) for row in steps]
    detail["tags"] = [row["tag"] for row in tags]
    return detail


def normalize_ingredient(connection, ingredient: str) -> str:
    normalized = ingredient.strip().lower()
    row = connection.execute(
        "SELECT ingredient_name FROM ingredient_aliases WHERE alias = ?",
        (normalized,),
    ).fetchone()
    return row["ingredient_name"] if row else normalized


def normalize_ingredients(connection, ingredients: Iterable[str]) -> set[str]:
    return {
        normalize_ingredient(connection, ingredient)
        for ingredient in ingredients
        if ingredient.strip()
    }


def find_recipe_matches(
    db_path: Path,
    available_ingredients: Iterable[str],
    limit: int = 10,
) -> list[RecipeMatch]:
    with connect(db_path) as connection:
        raw_terms = {
            ingredient.strip().lower()
            for ingredient in available_ingredients
            if ingredient.strip()
        }
        available = normalize_ingredients(connection, available_ingredients)
        substitution_rows = connection.execute(
            "SELECT DISTINCT ingredient_name FROM substitutions"
        ).fetchall()
        substitutable = {row["ingredient_name"] for row in substitution_rows}

        recipes = connection.execute(
            """
            SELECT id, title
            FROM recipes
            ORDER BY title
            """
        ).fetchall()

        matches: list[RecipeMatch] = []
        for recipe in recipes:
            ingredient_rows = connection.execute(
                """
                SELECT ingredient_name, MIN(position) AS first_position
                FROM recipe_ingredients
                WHERE recipe_id = ? AND optional = 0
                GROUP BY ingredient_name
                ORDER BY first_position
                """,
                (recipe["id"],),
            ).fetchall()
            required = {row["ingredient_name"] for row in ingredient_rows}
            matched = sorted(required & available)
            if not matched:
                continue
            missing = sorted(required - available)
            substitutable_missing = sorted(set(missing) & substitutable)
            weights = {
                row["ingredient_name"]: 3 if row["first_position"] <= 2 else 1
                for row in ingredient_rows
            }
            required_weight = sum(weights.values())
            matched_weight = sum(weights[name] for name in matched)
            required_count = len(required)
            match_score = matched_weight / required_weight if required_weight else 0.0
            title = recipe["title"]
            title_bonus = 0.05 if any(term in title.lower() for term in raw_terms) else 0.0
            match_score = min(1.0, match_score + title_bonus)
            can_make = not missing
            can_make_with_substitutions = bool(missing) and len(substitutable_missing) == len(missing)

            matches.append(
                RecipeMatch(
                    id=recipe["id"],
                    title=title,
                    matched_ingredients=matched,
                    missing_ingredients=missing,
                    substitutable_missing_ingredients=substitutable_missing,
                    required_ingredient_count=required_count,
                    match_score=round(match_score, 4),
                    can_make=can_make,
                    can_make_with_substitutions=can_make_with_substitutions,
                )
            )

    matches.sort(
        key=lambda match: (
            match.match_score,
            match.can_make,
            match.can_make_with_substitutions,
            -len(match.missing_ingredients),
            match.title,
        ),
        reverse=True,
    )
    return matches[:limit]


def find_exact_substitutions(
    db_path: Path,
    ingredient: str,
    context: str | None = None,
) -> list[dict]:
    with connect(db_path) as connection:
        normalized = normalize_ingredient(connection, ingredient)
        params: list[str] = [normalized]
        context_clause = ""
        if context:
            context_clause = "AND substitutions.context = ?"
            params.append(context.strip().lower())

        rows = connection.execute(
            f"""
            SELECT
              substitutions.id AS substitution_id,
              substitutions.ingredient_name,
              substitutions.context,
              substitution_options.substitute_name,
              substitution_options.ratio,
              substitution_options.household_likelihood,
              substitution_options.notes
            FROM substitutions
            JOIN substitution_options
              ON substitution_options.substitution_id = substitutions.id
            WHERE substitutions.ingredient_name = ?
            {context_clause}
            ORDER BY
              CASE substitution_options.household_likelihood
                WHEN 'high' THEN 1
                WHEN 'medium' THEN 2
                WHEN 'low' THEN 3
                ELSE 4
              END,
              substitution_options.position
            """,
            params,
        ).fetchall()

    return [dict(row) for row in rows]


def search_substitution_chunks(
    db_path: Path,
    query: str,
    top_k: int = 5,
    model_name: str = DEFAULT_EMBEDDING_MODEL,
) -> list[dict]:
    model = load_embedding_model(model_name)
    query_embedding = model.encode(query, normalize_embeddings=True)

    with connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT
              text_chunks.id,
              text_chunks.source_id,
              text_chunks.chunk_text,
              text_chunks.metadata_json,
              text_chunks.source_confidence,
              vec_chunks.distance
            FROM vec_chunks
            JOIN text_chunks ON text_chunks.id = vec_chunks.rowid
            WHERE vec_chunks.embedding MATCH ?
              AND k = ?
              AND text_chunks.chunk_type = 'substitution_option'
            ORDER BY vec_chunks.distance
            """,
            (sqlite_vec.serialize_float32(query_embedding), top_k),
        ).fetchall()

    return [dict(row) for row in rows]
