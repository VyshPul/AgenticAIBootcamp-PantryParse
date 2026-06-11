# PantryParse

PantryParse is a local RAG-powered recipe assistant that matches pantry ingredients to recipes and suggests practical ingredient substitutions.

## What It Does

- Matches available pantry ingredients to recipe names.
- Shows full ingredients and instructions after a recipe is selected.
- Suggests substitutions for missing ingredients.
- Supports natural-language recipe and substitution questions in Kitchen Chat.
- Lets users maintain a pantry list and add detected ingredients from pantry photos using OCR.

## RAG Architecture

PantryParse uses a hybrid RAG approach:

- SQLite stores structured recipe, ingredient, instruction, and substitution data.
- sqlite-vec stores vector embeddings for semantic retrieval over recipe and substitution chunks.
- BAAI/bge-small-en-v1.5 runs locally for embeddings.
- LangGraph routes user questions between recipe search and substitution search.
- FastAPI exposes retrieval endpoints used by the Streamlit app.

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/ingest.py
```

Run the API:

```bash
python -m uvicorn app.api:app --host 127.0.0.1 --port 8000
```

Run the Streamlit app:

```bash
streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

Open:

```text
http://127.0.0.1:8501
```

## Tests

```bash
pytest
```

