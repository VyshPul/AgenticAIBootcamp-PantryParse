from __future__ import annotations

import sqlite3
from pathlib import Path

import sqlite_vec


EMBEDDING_DIMENSIONS = 384


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS canonical_ingredients (
  name TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS ingredient_aliases (
  alias TEXT PRIMARY KEY,
  ingredient_name TEXT NOT NULL,
  FOREIGN KEY (ingredient_name) REFERENCES canonical_ingredients(name)
);

CREATE TABLE IF NOT EXISTS recipes (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  description TEXT,
  cuisine TEXT,
  meal_type TEXT,
  difficulty TEXT,
  total_time_minutes INTEGER,
  source_path TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  recipe_id TEXT NOT NULL,
  ingredient_name TEXT NOT NULL,
  raw_text TEXT NOT NULL,
  quantity REAL,
  unit TEXT,
  optional INTEGER NOT NULL DEFAULT 0,
  position INTEGER NOT NULL,
  FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS recipe_steps (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  recipe_id TEXT NOT NULL,
  step_number INTEGER NOT NULL,
  instruction TEXT NOT NULL,
  FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS recipe_tags (
  recipe_id TEXT NOT NULL,
  tag TEXT NOT NULL,
  PRIMARY KEY (recipe_id, tag),
  FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS substitutions (
  id TEXT PRIMARY KEY,
  ingredient_name TEXT NOT NULL,
  context TEXT NOT NULL,
  source_path TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS substitution_options (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  substitution_id TEXT NOT NULL,
  substitute_name TEXT NOT NULL,
  ratio TEXT,
  household_likelihood TEXT,
  notes TEXT,
  position INTEGER NOT NULL,
  FOREIGN KEY (substitution_id) REFERENCES substitutions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS substitution_best_for (
  option_id INTEGER NOT NULL,
  value TEXT NOT NULL,
  FOREIGN KEY (option_id) REFERENCES substitution_options(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS substitution_avoid_for (
  option_id INTEGER NOT NULL,
  value TEXT NOT NULL,
  FOREIGN KEY (option_id) REFERENCES substitution_options(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS text_chunks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chunk_key TEXT NOT NULL UNIQUE,
  source_type TEXT NOT NULL,
  source_id TEXT NOT NULL,
  recipe_id TEXT,
  chunk_type TEXT NOT NULL,
  chunk_text TEXT NOT NULL,
  metadata_json TEXT NOT NULL,
  source_confidence REAL NOT NULL
);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.enable_load_extension(True)
    sqlite_vec.load(connection)
    return connection


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA_SQL)
    connection.execute(
        f"""
        CREATE VIRTUAL TABLE IF NOT EXISTS vec_chunks
        USING vec0(embedding float[{EMBEDDING_DIMENSIONS}])
        """
    )


def clear_ingested_data(connection: sqlite3.Connection) -> None:
    tables = [
        "vec_chunks",
        "substitution_avoid_for",
        "substitution_best_for",
        "substitution_options",
        "substitutions",
        "text_chunks",
        "recipe_tags",
        "recipe_steps",
        "recipe_ingredients",
        "recipes",
        "ingredient_aliases",
        "canonical_ingredients",
    ]
    for table in tables:
        connection.execute(f"DELETE FROM {table}")
