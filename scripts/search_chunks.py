from __future__ import annotations

import argparse
import sys
from pathlib import Path

import sqlite_vec

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import connect
from scripts.ingest import DEFAULT_DB_PATH, DEFAULT_EMBEDDING_MODEL, load_embedding_model


def search_chunks(db_path: Path, query: str, top_k: int, model_name: str) -> list[dict]:
    model = load_embedding_model(model_name)
    query_embedding = model.encode(query, normalize_embeddings=True)

    with connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT
              text_chunks.id,
              text_chunks.source_type,
              text_chunks.source_id,
              text_chunks.chunk_type,
              text_chunks.chunk_text,
              text_chunks.source_confidence,
              vec_chunks.distance
            FROM vec_chunks
            JOIN text_chunks ON text_chunks.id = vec_chunks.rowid
            WHERE vec_chunks.embedding MATCH ? AND k = ?
            ORDER BY vec_chunks.distance
            """,
            (sqlite_vec.serialize_float32(query_embedding), top_k),
        ).fetchall()

    return [dict(row) for row in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description="Semantic search over PantryParse chunks.")
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--embedding-model", default=DEFAULT_EMBEDDING_MODEL)
    args = parser.parse_args()

    rows = search_chunks(args.db_path, args.query, args.top_k, args.embedding_model)
    for index, row in enumerate(rows, start=1):
        print(f"{index}. {row['chunk_type']} ({row['source_type']}:{row['source_id']})")
        print(f"   distance={row['distance']:.4f} confidence={row['source_confidence']:.2f}")
        print(f"   {row['chunk_text'][:240]}")


if __name__ == "__main__":
    main()
