from fastapi.testclient import TestClient

from app.api import app
from scripts.ingest import DEFAULT_CORPUS_DIR, DEFAULT_DB_PATH, ingest


def setup_module() -> None:
    ingest(DEFAULT_CORPUS_DIR, DEFAULT_DB_PATH, reset=True)


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_query_recipe_search() -> None:
    response = client.post(
        "/query",
        json={
            "query": "What can I make with flour, sugar, butter, eggs, milk, vanilla, baking powder, salt?"
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "recipe_search"
    assert "Basic Vanilla Cake" in data["answer"]
    assert data["recipe_matches"][0]["id"] == "vanilla_cake_basic"


def test_query_substitution_search() -> None:
    response = client.post(
        "/query",
        json={"query": "What can I use instead of eggs in cake?"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "substitution_search"
    assert data["missing_ingredient"] == "eggs"
    assert data["exact_substitutions"]


def test_recipes_match() -> None:
    response = client.post(
        "/recipes/match",
        json={
            "ingredients": [
                "flour",
                "sugar",
                "butter",
                "eggs",
                "milk",
                "vanilla",
                "baking powder",
                "salt",
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["matches"][0]["id"] == "vanilla_cake_basic"


def test_recipes_list_by_cooking_type() -> None:
    response = client.get("/recipes", params={"cooking_type": "baking"})

    assert response.status_code == 200
    recipe_ids = {recipe["id"] for recipe in response.json()["recipes"]}
    assert "vanilla_cake_basic" in recipe_ids
    assert "chocolate_cake_basic" in recipe_ids


def test_cuisines() -> None:
    response = client.get("/cuisines")

    assert response.status_code == 200
    assert set(response.json()["cuisines"]) == {
        "american",
        "indian",
        "italian",
        "mediterranean",
        "mexican",
    }


def test_recipes_list_continental_maps_american() -> None:
    response = client.get("/recipes", params={"cuisine": "continental"})

    assert response.status_code == 200
    recipe_ids = {recipe["id"] for recipe in response.json()["recipes"]}
    assert "vanilla_cake_basic" in recipe_ids


def test_recipe_detail() -> None:
    response = client.get("/recipes/vanilla_cake_basic")

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Basic Vanilla Cake"
    assert data["ingredients"]
    assert data["instructions"]


def test_substitutions() -> None:
    response = client.post(
        "/substitutions",
        json={"ingredient": "eggs", "context": "baking"},
    )

    assert response.status_code == 200
    names = {row["substitute_name"] for row in response.json()["substitutions"]}
    assert "plain yogurt" in names
