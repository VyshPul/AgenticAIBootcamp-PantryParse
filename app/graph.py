from __future__ import annotations

import re
from pathlib import Path
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.db import connect
from app.retrieval import (
    RecipeMatch,
    find_exact_substitutions,
    find_recipe_matches,
    search_substitution_chunks,
)
from scripts.ingest import DEFAULT_DB_PATH, DEFAULT_EMBEDDING_MODEL


Intent = Literal["recipe_search", "substitution_search", "unknown"]


class PantryParseState(TypedDict, total=False):
    query: str
    db_path: Path
    embedding_model: str
    intent: Intent
    ingredients: list[str]
    missing_ingredient: str | None
    context: str | None
    recipe_matches: list[RecipeMatch]
    exact_substitutions: list[dict]
    semantic_substitutions: list[dict]
    answer: str


SUBSTITUTION_MARKERS = [
    "substitute",
    "substitution",
    "instead of",
    "replace",
    "replacement",
    "do not have",
    "don't have",
    "dont have",
    "doesnt have",
    "doesn't have",
    "without",
    "no ",
]

RECIPE_MARKERS = [
    "what can i make",
    "what recipe",
    "recipes",
    "make with",
    "cook with",
    "i have",
]

STOP_WORDS = {
    "and",
    "with",
    "what",
    "can",
    "make",
    "recipe",
    "recipes",
    "using",
    "have",
    "i",
    "a",
    "an",
    "the",
    "for",
    "in",
    "to",
    "of",
}


def classify_intent(state: PantryParseState) -> PantryParseState:
    query = state["query"].lower()
    if any(marker in query for marker in SUBSTITUTION_MARKERS):
        return {"intent": "substitution_search"}
    if any(marker in query for marker in RECIPE_MARKERS):
        return {"intent": "recipe_search"}
    if find_mentioned_ingredients(state.get("db_path", DEFAULT_DB_PATH), query):
        return {"intent": "recipe_search"}
    return {"intent": "unknown"}


def find_mentioned_ingredients(db_path: Path, query: str) -> list[str]:
    normalized_query = re.sub(r"[^a-z0-9 ]", " ", query.lower())
    normalized_query = re.sub(r"\s+", " ", normalized_query).strip()
    if not normalized_query:
        return []

    with connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT alias, ingredient_name
            FROM (
                SELECT name AS alias, name AS ingredient_name FROM canonical_ingredients
                UNION
                SELECT alias, ingredient_name FROM ingredient_aliases
            )
            ORDER BY length(alias) DESC
            """
        ).fetchall()

    mentioned: list[str] = []
    seen: set[str] = set()
    for row in rows:
        alias = re.escape(row["alias"].lower())
        pattern = rf"(?<![a-z0-9]){alias}(?![a-z0-9])"
        if re.search(pattern, normalized_query) and row["ingredient_name"] not in seen:
            mentioned.append(row["ingredient_name"])
            seen.add(row["ingredient_name"])
    return mentioned


def extract_recipe_ingredients(state: PantryParseState) -> PantryParseState:
    query = state["query"].lower()
    mentioned = find_mentioned_ingredients(state.get("db_path", DEFAULT_DB_PATH), query)
    if mentioned:
        return {"ingredients": mentioned}

    query = re.sub(r"what can i make with|what recipes can i make with|what can i make|i have", "", query)
    query = re.sub(r"[^a-z0-9,% ]", " ", query)
    pieces = re.split(r",|\band\b|\bwith\b", query)
    ingredients = [
        piece.strip()
        for piece in pieces
        if piece.strip() and piece.strip() not in STOP_WORDS
    ]
    return {"ingredients": ingredients}


def extract_substitution_request(state: PantryParseState) -> PantryParseState:
    query = state["query"].lower()
    ingredient = None

    patterns = [
        r"instead of ([a-z\- ]+?)(?: in | for | to make | to cook |$)",
        r"replace ([a-z\- ]+?)(?: in | for | to make | to cook |$)",
        r"substitute ([a-z\- ]+?)(?: in | for | to make | to cook |$)",
        r"do not have ([a-z\- ]+?)(?: in | for | to make | to cook |$)",
        r"don't have ([a-z\- ]+?)(?: in | for | to make | to cook |$)",
        r"dont have ([a-z\- ]+?)(?: in | for | to make | to cook |$)",
        r"without ([a-z\- ]+?)(?: in | for | to make | to cook |$)",
        r"no ([a-z\- ]+?)(?: in | for | to make | to cook |$)",
    ]
    for pattern in patterns:
        match = re.search(pattern, query)
        if match:
            ingredient = match.group(1).strip()
            break

    if not ingredient:
        tokens = [
            token
            for token in re.sub(r"[^a-z0-9 ]", " ", query).split()
            if token not in STOP_WORDS and token not in {"substitute", "replace", "replacement"}
        ]
        ingredient = tokens[0] if tokens else None

    context = "baking" if any(word in query for word in ["cake", "bake", "baking", "pancake", "muffin"]) else None
    return {"missing_ingredient": ingredient, "context": context}


def retrieve_recipes(state: PantryParseState) -> PantryParseState:
    matches = find_recipe_matches(
        state.get("db_path", DEFAULT_DB_PATH),
        state.get("ingredients", []),
        limit=5,
    )
    return {"recipe_matches": matches}


def retrieve_substitutions(state: PantryParseState) -> PantryParseState:
    ingredient = state.get("missing_ingredient")
    if not ingredient:
        return {"exact_substitutions": [], "semantic_substitutions": []}

    db_path = state.get("db_path", DEFAULT_DB_PATH)
    exact = find_exact_substitutions(db_path, ingredient, context=state.get("context"))
    semantic = search_substitution_chunks(
        db_path,
        state["query"],
        top_k=5,
        model_name=state.get("embedding_model", DEFAULT_EMBEDDING_MODEL),
    )
    return {"exact_substitutions": exact, "semantic_substitutions": semantic}


def format_recipe_answer(state: PantryParseState) -> PantryParseState:
    if not state.get("ingredients"):
        return {
            "answer": (
                "Tell me at least one ingredient you have, like "
                "'What can I make with potato?'"
            )
        }

    matches = state.get("recipe_matches", [])
    if not matches:
        return {"answer": "I could not find matching recipes in the current corpus."}

    lines = ["Here are the best recipe matches:"]
    for match in matches[:3]:
        if match.can_make:
            status = "you can make this"
        elif match.can_make_with_substitutions:
            status = "you can make this with substitutions"
        else:
            status = "missing ingredients"

        lines.append(f"- {match.title}: {status} ({match.match_score:.0%} ingredient match)")
        if match.missing_ingredients:
            lines.append(f"  Missing: {', '.join(match.missing_ingredients)}")
        if match.substitutable_missing_ingredients:
            lines.append(
                f"  Substitutions known for: {', '.join(match.substitutable_missing_ingredients)}"
            )

    return {"answer": "\n".join(lines)}


def format_substitution_answer(state: PantryParseState) -> PantryParseState:
    exact = state.get("exact_substitutions", [])
    semantic = state.get("semantic_substitutions", [])

    if exact:
        ingredient = exact[0]["ingredient_name"]
        lines = [f"Good substitutes for {ingredient}:"]
        for row in exact[:4]:
            lines.append(f"- {row['substitute_name']}: {row['ratio']}")
            if row.get("notes"):
                lines.append(f"  {row['notes']}")
        return {"answer": "\n".join(lines)}

    if semantic:
        lines = ["I did not find an exact match, but these related substitution notes may help:"]
        for row in semantic[:3]:
            lines.append(f"- {row['chunk_text']}")
        return {"answer": "\n".join(lines)}

    return {"answer": "I could not find a substitution in the current corpus."}


def format_unknown_answer(state: PantryParseState) -> PantryParseState:
    return {
        "answer": (
            "I can help with recipe matching or ingredient substitutions. "
            "Try asking: 'What can I make with flour, sugar, milk, eggs?' "
            "or 'What can I use instead of eggs in cake?'"
        )
    }


def route_by_intent(state: PantryParseState) -> str:
    if state.get("intent") == "recipe_search":
        return "extract_recipe_ingredients"
    if state.get("intent") == "substitution_search":
        return "extract_substitution_request"
    return "format_unknown_answer"


def build_graph():
    graph = StateGraph(PantryParseState)
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("extract_recipe_ingredients", extract_recipe_ingredients)
    graph.add_node("retrieve_recipes", retrieve_recipes)
    graph.add_node("format_recipe_answer", format_recipe_answer)
    graph.add_node("extract_substitution_request", extract_substitution_request)
    graph.add_node("retrieve_substitutions", retrieve_substitutions)
    graph.add_node("format_substitution_answer", format_substitution_answer)
    graph.add_node("format_unknown_answer", format_unknown_answer)

    graph.add_edge(START, "classify_intent")
    graph.add_conditional_edges(
        "classify_intent",
        route_by_intent,
        {
            "extract_recipe_ingredients": "extract_recipe_ingredients",
            "extract_substitution_request": "extract_substitution_request",
            "format_unknown_answer": "format_unknown_answer",
        },
    )
    graph.add_edge("extract_recipe_ingredients", "retrieve_recipes")
    graph.add_edge("retrieve_recipes", "format_recipe_answer")
    graph.add_edge("format_recipe_answer", END)
    graph.add_edge("extract_substitution_request", "retrieve_substitutions")
    graph.add_edge("retrieve_substitutions", "format_substitution_answer")
    graph.add_edge("format_substitution_answer", END)
    graph.add_edge("format_unknown_answer", END)

    return graph.compile()


def answer_query(
    query: str,
    db_path: Path = DEFAULT_DB_PATH,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL,
) -> PantryParseState:
    graph = build_graph()
    return graph.invoke(
        {
            "query": query,
            "db_path": db_path,
            "embedding_model": embedding_model,
        }
    )
