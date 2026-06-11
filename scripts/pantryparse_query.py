from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.graph import answer_query
from scripts.ingest import DEFAULT_DB_PATH, DEFAULT_EMBEDDING_MODEL


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask PantryParse a recipe or substitution question.")
    parser.add_argument("query")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--embedding-model", default=DEFAULT_EMBEDDING_MODEL)
    args = parser.parse_args()

    state = answer_query(args.query, db_path=args.db_path, embedding_model=args.embedding_model)
    print(state["answer"])


if __name__ == "__main__":
    main()
