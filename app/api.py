from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.graph import answer_query
from app.retrieval import (
    find_exact_substitutions,
    find_recipe_matches,
    get_recipe_detail,
    list_cuisines,
    list_ingredients,
    list_recipes,
)
from scripts.ingest import DEFAULT_DB_PATH, DEFAULT_EMBEDDING_MODEL


app = FastAPI(
    title="PantryParse API",
    description="Local recipe matching and ingredient substitution API.",
    version="0.1.0",
)


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1)


class QueryResponse(BaseModel):
    intent: str
    answer: str
    ingredients: list[str] = []
    missing_ingredient: str | None = None
    context: str | None = None
    recipe_matches: list[dict[str, Any]] = []
    exact_substitutions: list[dict[str, Any]] = []
    semantic_substitutions: list[dict[str, Any]] = []


class RecipeMatchRequest(BaseModel):
    ingredients: list[str] = Field(..., min_length=1)
    limit: int = Field(10, ge=1, le=25)


class RecipeMatchResponse(BaseModel):
    matches: list[dict[str, Any]]


class RecipeListResponse(BaseModel):
    recipes: list[dict[str, Any]]


class IngredientListResponse(BaseModel):
    ingredients: list[str]


class CuisineListResponse(BaseModel):
    cuisines: list[str]


class SubstitutionRequest(BaseModel):
    ingredient: str = Field(..., min_length=1)
    context: str | None = "baking"


class SubstitutionResponse(BaseModel):
    substitutions: list[dict[str, Any]]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    state = answer_query(
        request.query,
        db_path=DEFAULT_DB_PATH,
        embedding_model=DEFAULT_EMBEDDING_MODEL,
    )
    recipe_matches = [
        asdict(match)
        for match in state.get("recipe_matches", [])
    ]
    return QueryResponse(
        intent=state.get("intent", "unknown"),
        answer=state["answer"],
        ingredients=state.get("ingredients", []),
        missing_ingredient=state.get("missing_ingredient"),
        context=state.get("context"),
        recipe_matches=recipe_matches,
        exact_substitutions=state.get("exact_substitutions", []),
        semantic_substitutions=state.get("semantic_substitutions", []),
    )


@app.post("/recipes/match", response_model=RecipeMatchResponse)
def recipes_match(request: RecipeMatchRequest) -> RecipeMatchResponse:
    matches = find_recipe_matches(
        DEFAULT_DB_PATH,
        request.ingredients,
        limit=request.limit,
    )
    return RecipeMatchResponse(matches=[asdict(match) for match in matches])


@app.get("/ingredients", response_model=IngredientListResponse)
def ingredients() -> IngredientListResponse:
    return IngredientListResponse(ingredients=list_ingredients(DEFAULT_DB_PATH))


@app.get("/cuisines", response_model=CuisineListResponse)
def cuisines() -> CuisineListResponse:
    return CuisineListResponse(cuisines=list_cuisines(DEFAULT_DB_PATH))


@app.get("/recipes", response_model=RecipeListResponse)
def recipes(cuisine: str | None = None, cooking_type: str | None = None) -> RecipeListResponse:
    return RecipeListResponse(
        recipes=list_recipes(
            DEFAULT_DB_PATH,
            cuisine=cuisine,
            cooking_type=cooking_type,
        )
    )


@app.get("/recipes/{recipe_id}")
def recipe_detail(recipe_id: str) -> dict[str, Any]:
    recipe = get_recipe_detail(DEFAULT_DB_PATH, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


@app.post("/substitutions", response_model=SubstitutionResponse)
def substitutions(request: SubstitutionRequest) -> SubstitutionResponse:
    rows = find_exact_substitutions(
        DEFAULT_DB_PATH,
        request.ingredient,
        context=request.context,
    )
    return SubstitutionResponse(substitutions=rows)
