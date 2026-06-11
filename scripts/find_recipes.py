from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.retrieval import find_recipe_matches
from scripts.ingest import DEFAULT_DB_PATH


def main() -> None:
    parser = argparse.ArgumentParser(description="Find recipes from available ingredients.")
    parser.add_argument("ingredients", help="Comma-separated ingredient list.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()

    ingredients = [ingredient.strip() for ingredient in args.ingredients.split(",")]
    matches = find_recipe_matches(args.db_path, ingredients, limit=args.limit)

    for index, match in enumerate(matches, start=1):
        status = "can make" if match.can_make else "missing ingredients"
        if match.can_make_with_substitutions:
            status = "can make with substitutions"

        print(f"{index}. {match.title} ({status}, score={match.match_score:.2f})")
        print(f"   matched: {', '.join(match.matched_ingredients) or 'none'}")
        print(f"   missing: {', '.join(match.missing_ingredients) or 'none'}")
        if match.substitutable_missing_ingredients:
            print(f"   substitutions known for: {', '.join(match.substitutable_missing_ingredients)}")


if __name__ == "__main__":
    main()
