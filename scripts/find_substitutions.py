from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.retrieval import find_exact_substitutions, search_substitution_chunks
from scripts.ingest import DEFAULT_DB_PATH, DEFAULT_EMBEDDING_MODEL


def main() -> None:
    parser = argparse.ArgumentParser(description="Find ingredient substitutions.")
    parser.add_argument("ingredient")
    parser.add_argument("--context", default="baking")
    parser.add_argument("--query", help="Optional natural-language substitution query.")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--embedding-model", default=DEFAULT_EMBEDDING_MODEL)
    args = parser.parse_args()

    exact = find_exact_substitutions(args.db_path, args.ingredient, context=args.context)
    print("Exact substitutions:")
    for index, row in enumerate(exact, start=1):
        print(f"{index}. {row['substitute_name']} ({row['household_likelihood']})")
        print(f"   ratio: {row['ratio']}")
        print(f"   notes: {row['notes']}")

    if args.query:
        print("\nSemantic matches:")
        semantic = search_substitution_chunks(
            args.db_path,
            args.query,
            top_k=args.top_k,
            model_name=args.embedding_model,
        )
        for index, row in enumerate(semantic, start=1):
            print(f"{index}. distance={row['distance']:.4f} confidence={row['source_confidence']:.2f}")
            print(f"   {row['chunk_text'][:240]}")


if __name__ == "__main__":
    main()
