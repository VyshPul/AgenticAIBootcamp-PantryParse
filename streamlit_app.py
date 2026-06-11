from __future__ import annotations

import html
import os
import re
from pathlib import Path
from typing import Any

import pytesseract
import requests
import streamlit as st
from PIL import Image


API_BASE_URL = os.getenv("PANTRYPARSE_API_URL", "http://127.0.0.1:8000")
ROOT = Path(__file__).resolve().parent
HERO_IMAGE = ROOT / "assets" / "pantryparse_hero.png"


st.set_page_config(
    page_title="PantryParse",
    page_icon="🍰",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            --pantry-green: #18704a;
            --pantry-green-dark: #0f4d34;
            --pantry-brown: #7a5130;
            --pantry-brown-dark: #4b3323;
            --pantry-brown-soft: #d8c2a8;
            --pantry-grey: #5f665f;
            --pantry-cream: #fffdf8;
            --pantry-panel: #ffffff;
            --pantry-ink: #20241f;
        }

        .stApp {
            background: linear-gradient(180deg, #fffdf8 0%, #f4eee5 100%);
            color: var(--pantry-ink);
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #3b2a20 0%, #1f2d25 100%);
        }

        [data-testid="stSidebar"] * {
            color: #fff8ec;
        }

        h1, h2, h3, h4, h5, h6, p, label, span, div {
            color: var(--pantry-ink);
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] div {
            color: #fffdf8;
        }

        .hero {
            border: 1px solid rgba(75, 51, 35, 0.14);
            border-radius: 8px;
            padding: 1rem;
            background: rgba(255, 255, 255, 0.86);
            box-shadow: 0 10px 24px rgba(75, 51, 35, 0.10);
        }

        .hero h1 {
            margin: 0;
            color: var(--pantry-green-dark);
            letter-spacing: 0;
        }

        .hero p {
            color: var(--pantry-brown-dark);
            margin-bottom: 0;
        }

        .metric-card {
            border: 1px solid rgba(75, 51, 35, 0.14);
            border-radius: 8px;
            padding: 0.75rem;
            background: var(--pantry-panel);
        }

        .recipe-card {
            border-left: 5px solid var(--pantry-green);
            border-radius: 8px;
            padding: 0.8rem 0.9rem;
            margin: 0.6rem 0;
            background: var(--pantry-panel);
            box-shadow: 0 4px 14px rgba(75, 51, 35, 0.08);
        }

        .recipe-card strong {
            color: var(--pantry-green-dark);
        }

        .recipe-card small,
        .recipe-card span {
            color: var(--pantry-grey);
        }

        .detail-panel {
            border: 1px solid rgba(75, 51, 35, 0.16);
            border-radius: 8px;
            padding: 1rem;
            background: var(--pantry-panel);
            box-shadow: 0 6px 18px rgba(75, 51, 35, 0.08);
        }

        .detail-panel h3 {
            color: var(--pantry-green-dark);
            margin-top: 0;
        }

        .detail-panel li,
        .detail-panel p,
        .detail-panel small {
            color: var(--pantry-ink);
        }

        .future-note {
            border: 1px dashed rgba(122, 81, 48, 0.55);
            border-radius: 8px;
            padding: 0.8rem;
            background: rgba(216, 194, 168, 0.25);
            color: var(--pantry-brown-dark);
        }

        div.stButton > button,
        div.stDownloadButton > button {
            border-radius: 8px;
            border: 1px solid var(--pantry-green);
            background: var(--pantry-green);
            color: white;
        }

        div.stButton > button:hover {
            border-color: var(--pantry-green-dark);
            background: var(--pantry-green-dark);
            color: white;
        }

        [data-testid="stTabs"] button {
            color: var(--pantry-brown-dark);
            font-weight: 700;
        }

        [data-testid="stTabs"] button[aria-selected="true"] {
            color: var(--pantry-green-dark);
        }

        [data-testid="stChatMessage"] {
            background: rgba(255, 255, 255, 0.76);
            border: 1px solid rgba(75, 51, 35, 0.12);
            border-radius: 8px;
        }

        .chat-turn {
            border: 1px solid rgba(75, 51, 35, 0.16);
            border-radius: 8px;
            background: #ffffff;
            box-shadow: 0 6px 18px rgba(75, 51, 35, 0.08);
            margin: 0.85rem 0;
            overflow: hidden;
        }

        .chat-request,
        .chat-response {
            padding: 0.9rem 1rem;
        }

        .chat-request {
            background: #f4eee5;
            border-bottom: 1px solid rgba(75, 51, 35, 0.12);
        }

        .chat-response {
            background: #ffffff;
        }

        .chat-label {
            color: var(--pantry-green-dark);
            font-size: 0.78rem;
            font-weight: 800;
            letter-spacing: 0;
            margin-bottom: 0.35rem;
            text-transform: uppercase;
        }

        .chat-text {
            color: var(--pantry-ink);
            white-space: pre-wrap;
            line-height: 1.5;
        }

        .chat-welcome {
            border-left: 5px solid var(--pantry-green);
            border-radius: 8px;
            background: #ffffff;
            color: var(--pantry-brown-dark);
            padding: 0.9rem 1rem;
            margin: 0.85rem 0;
            box-shadow: 0 4px 14px rgba(75, 51, 35, 0.08);
        }

        [data-baseweb="tag"] {
            background-color: #e7f1ea !important;
            border: 1px solid rgba(24, 112, 74, 0.35) !important;
        }

        [data-baseweb="tag"] span {
            color: var(--pantry-green-dark) !important;
        }

        .stMultiSelect label,
        .stTextInput label,
        .stSelectbox label {
            color: var(--pantry-brown-dark) !important;
            font-weight: 700;
        }

        [data-baseweb="select"] > div,
        [data-baseweb="select"] div,
        [data-baseweb="popover"],
        [data-baseweb="popover"] *,
        [data-baseweb="popover"] [role="listbox"],
        [data-baseweb="popover"] [role="listbox"] *,
        [data-baseweb="menu"],
        [data-baseweb="menu"] *,
        [role="listbox"],
        [role="listbox"] *,
        [role="option"],
        [role="option"] *,
        [data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] [data-baseweb="select"] div {
            background-color: #ffffff !important;
            color: #20241f !important;
        }

        [data-baseweb="select"] *,
        [data-baseweb="select"] span,
        [data-baseweb="select"] input,
        [data-baseweb="popover"] li,
        [data-baseweb="popover"] li *,
        [data-baseweb="menu"] li,
        [data-baseweb="menu"] li *,
        [role="option"],
        [role="option"] *,
        [data-testid="stSidebar"] [data-baseweb="select"] *,
        [data-testid="stSidebar"] [data-baseweb="select"] span,
        [data-testid="stSidebar"] [data-baseweb="select"] input {
            color: #20241f !important;
            -webkit-text-fill-color: #20241f !important;
        }

        [data-baseweb="select"] svg,
        [data-testid="stSidebar"] [data-baseweb="select"] svg {
            fill: #20241f !important;
            color: #20241f !important;
        }

        [role="option"]:hover,
        [aria-selected="true"] {
            background-color: #e7f1ea !important;
            color: #20241f !important;
        }

        [data-baseweb="popover"] [role="option"]:hover,
        [data-baseweb="popover"] [aria-selected="true"] {
            background-color: #e7f1ea !important;
            color: #20241f !important;
        }

        .pantry-copy {
            color: var(--pantry-brown-dark);
            font-weight: 600;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def api_get(path: str, **params: Any) -> dict[str, Any]:
    response = requests.get(f"{API_BASE_URL}{path}", params=params, timeout=20)
    response.raise_for_status()
    return response.json()


def api_post(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.post(f"{API_BASE_URL}{path}", json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=30)
def get_ingredients() -> list[str]:
    return api_get("/ingredients")["ingredients"]


@st.cache_data(ttl=30)
def get_cuisines() -> list[str]:
    return api_get("/cuisines")["cuisines"]


@st.cache_data(ttl=30)
def get_recipes(cuisine: str | None = None, cooking_type: str | None = None) -> list[dict[str, Any]]:
    params = {}
    if cuisine:
        params["cuisine"] = cuisine
    if cooking_type:
        params["cooking_type"] = cooking_type
    return api_get("/recipes", **params)["recipes"]


@st.cache_data(ttl=30)
def get_recipe_detail(recipe_id: str) -> dict[str, Any]:
    return api_get(f"/recipes/{recipe_id}")


def render_recipe_card(recipe: dict[str, Any]) -> None:
    tags = ", ".join(recipe.get("tags", [])) or "No tags yet"
    st.markdown(
        f"""
        <div class="recipe-card">
          <strong>{recipe["title"]}</strong><br/>
          <span>{recipe.get("description") or ""}</span><br/>
          <small>{recipe.get("cuisine", "unknown").title()} · {recipe.get("meal_type", "meal").title()} · {recipe.get("difficulty", "unknown").title()} · {recipe.get("total_time_minutes", "?")} min</small><br/>
          <small>{tags}</small>
        </div>
        """,
        unsafe_allow_html=True,
    )


def parse_pantry_list(raw_items: str) -> list[str]:
    items = [
        item.strip().lower()
        for item in raw_items.replace("\n", ",").split(",")
        if item.strip()
    ]
    return sorted(set(items))


def detect_ingredients_from_text(text: str, known_ingredients: list[str]) -> list[str]:
    normalized_text = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    normalized_text = re.sub(r"\s+", " ", normalized_text).strip()
    detected: list[str] = []
    seen: set[str] = set()
    for ingredient in sorted(known_ingredients, key=len, reverse=True):
        normalized_ingredient = re.escape(ingredient.lower())
        if re.search(rf"(?<![a-z0-9]){normalized_ingredient}(?![a-z0-9])", normalized_text):
            if ingredient not in seen:
                detected.append(ingredient)
                seen.add(ingredient)
    return sorted(detected)


def read_pantry_image(uploaded_file: Any, known_ingredients: list[str]) -> tuple[list[str], str]:
    image = Image.open(uploaded_file)
    text = pytesseract.image_to_string(image)
    return detect_ingredients_from_text(text, known_ingredients), text


def render_match_card(match: dict[str, Any]) -> None:
    if match["can_make"]:
        status = "Ready now"
    elif match["can_make_with_substitutions"]:
        status = "Ready with substitutions"
    else:
        status = "Needs more pantry items"

    missing = ", ".join(match["missing_ingredients"]) or "None"
    matched = ", ".join(match["matched_ingredients"]) or "None"
    substitutable = ", ".join(match["substitutable_missing_ingredients"]) or "None"

    st.markdown(
        f"""
        <div class="recipe-card">
          <strong>{match["title"]}</strong> · <span>{status}</span><br/>
          <small>Ingredient match: {match["match_score"]:.0%}</small><br/>
          <small>Matched: {matched}</small><br/>
          <small>Missing: {missing}</small><br/>
          <small>Substitutions known for: {substitutable}</small>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    col_text, col_image = st.columns([1.15, 1], vertical_alignment="center")
    with col_text:
        st.markdown(
            """
            <div class="hero">
              <h1>PantryParse</h1>
              <p>Recipe matching and practical ingredient substitutions from your pantry.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_image:
        if HERO_IMAGE.exists():
            st.image(str(HERO_IMAGE), width="stretch")
        else:
            st.markdown(
                """
                <div class="future-note">
                  Add <code>assets/pantryparse_hero.png</code> to show the PantryParse reference image here.
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_sidebar() -> None:
    st.sidebar.title("PantryParse")
    st.sidebar.caption("Your kitchen buddy")
    st.sidebar.divider()

    if "saved_pantry_list" not in st.session_state:
        st.session_state.saved_pantry_list = []
    if "show_pantry_list_editor" not in st.session_state:
        st.session_state.show_pantry_list_editor = False
    if "pantry_list_text" not in st.session_state:
        st.session_state.pantry_list_text = ", ".join(st.session_state.saved_pantry_list)

    if st.sidebar.button("MyPantryList", width="stretch"):
        st.session_state.show_pantry_list_editor = not st.session_state.show_pantry_list_editor

    if st.session_state.show_pantry_list_editor:
        st.sidebar.markdown("Add pantry items separated by commas or new lines.")
        uploaded_pantry_image = st.sidebar.file_uploader(
            "Upload pantry pic",
            type=["png", "jpg", "jpeg"],
            key="pantry_image_upload",
        )
        if uploaded_pantry_image:
            st.sidebar.image(uploaded_pantry_image, width="stretch")
            try:
                with st.sidebar.spinner("Reading pantry pic..."):
                    detected_items, ocr_text = read_pantry_image(uploaded_pantry_image, get_ingredients())
            except pytesseract.TesseractNotFoundError:
                st.sidebar.error("Tesseract OCR is not installed or not available on PATH.")
                detected_items = []
                ocr_text = ""
            except Exception as exc:
                st.sidebar.error(f"Could not read this image. {exc}")
                detected_items = []
                ocr_text = ""

            if detected_items:
                chosen_items = st.sidebar.multiselect(
                    "Detected ingredients",
                    options=detected_items,
                    default=detected_items,
                    key="detected_pantry_items",
                )
                if st.sidebar.button("Add Detected Items", width="stretch"):
                    merged_items = sorted(set(st.session_state.saved_pantry_list + chosen_items))
                    st.session_state.saved_pantry_list = merged_items
                    st.session_state.pantry_list_text = ", ".join(merged_items)
                    st.sidebar.success(f"Added {len(chosen_items)} detected pantry items.")
                    st.rerun()
            elif ocr_text:
                st.sidebar.info("I read the image, but did not match known ingredient names. You can type items below.")

        pantry_text = st.sidebar.text_area(
            "Pantry items",
            placeholder="potato, onion, tomato, egg, milk",
            height=140,
            key="pantry_list_text",
        )
        if st.sidebar.button("Save Pantry List", width="stretch"):
            st.session_state.saved_pantry_list = parse_pantry_list(pantry_text)
            st.sidebar.success(f"Saved {len(st.session_state.saved_pantry_list)} pantry items.")


def render_chat_tab() -> None:
    st.subheader("Kitchen Chat")

    if "chat_turns" not in st.session_state:
        st.session_state.chat_turns = []

    st.markdown(
        """
        <div class="chat-welcome">
          Ask what you can make, or what to use when an ingredient is missing.
        </div>
        """,
        unsafe_allow_html=True,
    )

    for turn in st.session_state.chat_turns:
        request = html.escape(turn["request"])
        response = html.escape(turn["response"])
        st.markdown(
            f"""
            <div class="chat-turn">
              <div class="chat-request">
                <div class="chat-label">You asked</div>
                <div class="chat-text">{request}</div>
              </div>
              <div class="chat-response">
                <div class="chat-label">PantryParse answered</div>
                <div class="chat-text">{response}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    prompt = st.chat_input("Ask PantryParse")
    if prompt:
        query = prompt
        pantry_items = st.session_state.get("current_pantry_items", [])
        if pantry_items and "what can i make" in prompt.lower() and " with " not in prompt.lower():
            query = f"{prompt} with {', '.join(pantry_items)}"

        with st.spinner("Checking your pantry corpus..."):
            try:
                result = api_post("/query", {"query": query})
                answer = result["answer"]
            except requests.RequestException as exc:
                answer = f"The PantryParse API is not reachable at `{API_BASE_URL}`. {exc}"
        st.session_state.chat_turns.append({"request": prompt, "response": answer})
        st.rerun()


def render_recipe_detail(recipe: dict[str, Any]) -> None:
    ingredients = recipe.get("ingredients", [])
    instructions = recipe.get("instructions", [])
    tags = ", ".join(recipe.get("tags", [])) or "No tags yet"

    st.markdown(
        f"""
        <div class="detail-panel">
          <h3>{recipe["title"]}</h3>
          <p>{recipe.get("description") or ""}</p>
          <small>{recipe.get("cuisine", "unknown").title()} · {recipe.get("meal_type", "meal").title()} · {recipe.get("difficulty", "unknown").title()} · {recipe.get("total_time_minutes", "?")} min</small><br/>
          <small>{tags}</small>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Ingredients")
    for ingredient in ingredients:
        st.markdown(f"- {ingredient['raw_text']}")

    st.markdown("#### Instructions")
    for step in instructions:
        st.markdown(f"{step['step_number']}. {step['instruction']}")


def render_browse_tab() -> None:
    st.subheader("Recipes")

    filter_col_1, filter_col_2 = st.columns(2)
    with filter_col_1:
        cuisine_options = ["Any"] + [cuisine.title() for cuisine in get_cuisines()]
        cuisine = st.selectbox("Cuisine", cuisine_options, index=0, key="browse_cuisine")
    with filter_col_2:
        cooking_type = st.selectbox("Cooking type", ["Any", "Baking", "Cooking", "Grill"], index=0, key="browse_cooking")

    filter_key = f"{cuisine}|{cooking_type}"
    if st.session_state.get("browse_filter_key") != filter_key:
        st.session_state.browse_filter_key = filter_key
        st.session_state.selected_recipe_id = None

    if cuisine == "Any" and cooking_type == "Any":
        st.markdown(
            """
            <div class="future-note">
            Choose a cuisine, cooking type, or both to browse matching recipes.
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    recipes = get_recipes(
        cuisine=None if cuisine == "Any" else cuisine.lower(),
        cooking_type=None if cooking_type == "Any" else cooking_type.lower(),
    )

    list_col, detail_col = st.columns([0.95, 1.35], gap="large")
    with list_col:
        st.caption(f"{len(recipes)} recipes found")
        if recipes:
            recipe_ids = {recipe["id"] for recipe in recipes}
            if st.session_state.selected_recipe_id not in recipe_ids:
                st.session_state.selected_recipe_id = None

            for recipe in recipes:
                if st.button(recipe["title"], key=f"view_{recipe['id']}", width="stretch"):
                    st.session_state.selected_recipe_id = recipe["id"]
        else:
            st.markdown(
                f"""
                <div class="future-note">
                The {cuisine} · {cooking_type} lane is ready, but the MVP corpus needs recipes for this category.
                </div>
                """,
                unsafe_allow_html=True,
            )

    with detail_col:
        if recipes and st.session_state.get("selected_recipe_id"):
            try:
                detail = get_recipe_detail(st.session_state.selected_recipe_id)
                render_recipe_detail(detail)
            except requests.RequestException as exc:
                st.error(f"Could not load recipe details. {exc}")
        else:
            st.markdown(
                """
                <div class="future-note">
                Select a recipe to see ingredients and instructions here.
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_pantry_tab() -> None:
    st.subheader("My Pantry")
    st.markdown(
        '<p class="pantry-copy">Add what you have at home and PantryParse will match recipes from the current corpus.</p>',
        unsafe_allow_html=True,
    )

    try:
        ingredients = get_ingredients()
    except requests.RequestException as exc:
        st.error(f"The PantryParse API is not reachable at `{API_BASE_URL}`. {exc}")
        return

    saved_items = st.session_state.get("saved_pantry_list", [])
    ingredient_options = sorted(set(ingredients + saved_items))

    selected = st.multiselect(
        "Ingredients you have",
        options=ingredient_options,
        default=[],
        key="pantry_selected_ingredients",
    )

    custom = st.text_input("Add custom pantry items", placeholder="cocoa powder, vegetable oil")
    pantry_items = selected[:]
    if custom.strip():
        pantry_items.extend(item.strip() for item in custom.split(",") if item.strip())
    st.session_state.current_pantry_items = pantry_items

    if st.button("Find Recipes", width="stretch"):
        if not pantry_items:
            st.warning("Add at least one pantry item.")
            return
        with st.spinner("Matching recipes..."):
            result = api_post("/recipes/match", {"ingredients": pantry_items, "limit": 10})
        st.session_state.pantry_matches = result["matches"]
        st.session_state.selected_pantry_recipe_id = None

    matches = st.session_state.get("pantry_matches", [])
    if matches:
        list_col, detail_col = st.columns([0.9, 1.4], gap="large")
        with list_col:
            st.caption(f"{len(matches)} recipe matches")
            for match in matches:
                st.markdown(
                    f"""
                    <div class="recipe-card">
                      <strong>{match["title"]}</strong><br/>
                      <small>{match["match_score"]:.0%} pantry signal · matched {len(match["matched_ingredients"])} ingredients</small>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button("View recipe", key=f"pantry_view_{match['id']}"):
                    st.session_state.selected_pantry_recipe_id = match["id"]

        with detail_col:
            selected_recipe_id = st.session_state.get("selected_pantry_recipe_id")
            if selected_recipe_id:
                try:
                    detail = get_recipe_detail(selected_recipe_id)
                    render_recipe_detail(detail)
                except requests.RequestException as exc:
                    st.error(f"Could not load recipe details. {exc}")
            else:
                st.markdown(
                    """
                    <div class="future-note">
                    Click a recipe name to see the full ingredients and instructions.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
    else:
        st.markdown(
            """
            <div class="future-note">
            Add pantry items and run matching to see recipes you can make now or with substitutions.
            </div>
            """,
            unsafe_allow_html=True,
        )


def main() -> None:
    inject_css()
    render_sidebar()
    render_header()

    st.divider()
    pantry_tab, chat_tab, browse_tab = st.tabs(
        ["My Pantry", "Kitchen Chat", "Recipes"]
    )

    with pantry_tab:
        render_pantry_tab()
    with chat_tab:
        render_chat_tab()
    with browse_tab:
        render_browse_tab()


if __name__ == "__main__":
    main()
