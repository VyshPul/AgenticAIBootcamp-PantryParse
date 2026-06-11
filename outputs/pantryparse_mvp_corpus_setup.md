# PantryParse MVP Corpus Setup

## Goal

Build a local-first RAG corpus for PantryParse that can answer two core questions:

1. What recipes can I make with these ingredients?
2. What can I substitute when I do not have an ingredient?

The MVP should stay small, structured, and easy to debug on a laptop.

## Recommended Local Stack

- App data: SQLite
- Vector search: sqlite-vec
- Recipe matching: SQL over normalized ingredients
- Substitution search: vector search plus structured filters
- Embeddings: local embedding model if you want fully offline, or API embeddings if convenience matters more

SQLite plus sqlite-vec keeps the app simple because structured recipe data and vector chunks live in one local database.

## Corpus Size

- 100 hand-curated recipes
- 50 common substitution records
- 1 canonical ingredient list

This is enough to test the product behavior without getting buried in noisy recipe data.

## Folder Layout

```text
corpus/
  recipes/
    pancakes_basic.json
    tomato_rice.json
    chickpea_curry.json
  substitutions/
    milk.json
    egg.json
    butter.json
  ingredients/
    canonical_ingredients.json
db/
  pantryparse.sqlite
scripts/
  ingest_corpus.py
  build_embeddings.py
  query_recipes.py
```

## Recipe Document Shape

```json
{
  "id": "pancakes_basic",
  "title": "Basic Pancakes",
  "description": "Simple breakfast pancakes made with flour, milk, egg, and butter.",
  "ingredients": [
    {
      "raw": "1 cup all-purpose flour",
      "name": "all-purpose flour",
      "quantity": 1,
      "unit": "cup",
      "optional": false
    },
    {
      "raw": "1 cup milk",
      "name": "milk",
      "quantity": 1,
      "unit": "cup",
      "optional": false
    }
  ],
  "instructions": [
    "Mix dry ingredients.",
    "Whisk wet ingredients.",
    "Combine and cook on a hot pan."
  ],
  "tags": ["breakfast", "vegetarian", "quick"],
  "cuisine": "american",
  "meal_type": "breakfast",
  "difficulty": "easy",
  "total_time_minutes": 20
}
```

## Substitution Document Shape

```json
{
  "id": "sub_milk_baking",
  "ingredient": "milk",
  "context": "baking",
  "substitutes": [
    {
      "name": "water plus butter",
      "ratio": "1 cup milk = 1 cup water plus 1.5 teaspoons butter",
      "household_likelihood": "high",
      "best_for": ["pancakes", "muffins", "quick breads"],
      "avoid_for": ["creamy sauces"],
      "notes": "Adds some fat back when milk is mainly providing liquid."
    },
    {
      "name": "plain yogurt thinned with water",
      "ratio": "3/4 cup yogurt plus 1/4 cup water = 1 cup milk",
      "household_likelihood": "medium",
      "best_for": ["cakes", "pancakes", "muffins"],
      "avoid_for": ["delicate sauces"],
      "notes": "Adds tang and works well in baked goods."
    }
  ]
}
```

## SQLite Schema

```sql
CREATE TABLE recipes (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  description TEXT,
  cuisine TEXT,
  meal_type TEXT,
  difficulty TEXT,
  total_time_minutes INTEGER
);

CREATE TABLE recipe_ingredients (
  recipe_id TEXT NOT NULL,
  ingredient_name TEXT NOT NULL,
  raw_text TEXT NOT NULL,
  quantity REAL,
  unit TEXT,
  optional INTEGER NOT NULL DEFAULT 0,
  FOREIGN KEY (recipe_id) REFERENCES recipes(id)
);

CREATE TABLE recipe_steps (
  recipe_id TEXT NOT NULL,
  step_number INTEGER NOT NULL,
  instruction TEXT NOT NULL,
  FOREIGN KEY (recipe_id) REFERENCES recipes(id)
);

CREATE TABLE substitutions (
  id TEXT PRIMARY KEY,
  ingredient_name TEXT NOT NULL,
  context TEXT NOT NULL
);

CREATE TABLE substitution_options (
  substitution_id TEXT NOT NULL,
  substitute_name TEXT NOT NULL,
  ratio TEXT,
  household_likelihood TEXT,
  notes TEXT,
  FOREIGN KEY (substitution_id) REFERENCES substitutions(id)
);

CREATE TABLE text_chunks (
  id TEXT PRIMARY KEY,
  source_type TEXT NOT NULL,
  source_id TEXT NOT NULL,
  chunk_text TEXT NOT NULL
);
```

Add sqlite-vec virtual tables after choosing the embedding dimension.

## Retrieval Flow

### Query: What can I make with these ingredients?

1. Normalize the user's pantry ingredients.
2. Compare pantry ingredients against `recipe_ingredients`.
3. Score recipes by:
   - number of matched required ingredients
   - number of missing required ingredients
   - whether missing ingredients have known substitutions
   - optional tag or time filters
4. Return:
   - recipes you can make now
   - recipes you can make with substitutions
   - recipes that are close but missing key ingredients

This should primarily use SQL, not vector search.

### Query: I do not have this ingredient. What can I use?

1. Normalize the missing ingredient.
2. Search exact substitutions by ingredient name.
3. Use vector search for context-sensitive phrasing, such as:
   - "replace egg in pancakes"
   - "no buttermilk for biscuits"
   - "substitute tomato paste in curry"
4. Rank substitutes by:
   - recipe context match
   - household likelihood
   - ratio availability
   - warnings or avoid cases

This should use both structured substitution data and vector search.

## First 50 Substitution Ingredients

Start with ingredients that appear often and are likely to be missing:

1. milk
2. egg
3. butter
4. buttermilk
5. all-purpose flour
6. baking powder
7. baking soda
8. sugar
9. brown sugar
10. honey
11. maple syrup
12. vegetable oil
13. olive oil
14. heavy cream
15. sour cream
16. yogurt
17. cream cheese
18. parmesan cheese
19. cheddar cheese
20. mozzarella cheese
21. tomato paste
22. tomato sauce
23. canned tomatoes
24. fresh tomatoes
25. garlic
26. onion
27. shallot
28. ginger
29. lemon juice
30. lime juice
31. vinegar
32. soy sauce
33. Worcestershire sauce
34. mustard
35. mayonnaise
36. cornstarch
37. breadcrumbs
38. oats
39. rice
40. pasta
41. chicken broth
42. vegetable broth
43. coconut milk
44. peanut butter
45. tahini
46. chili powder
47. cumin
48. paprika
49. oregano
50. basil

## Recipe Corpus Strategy

For the first 100 recipes, choose common household recipes with overlapping ingredients:

- 20 breakfast recipes
- 20 rice, pasta, and grain recipes
- 20 vegetarian mains
- 15 chicken or egg-based mains
- 15 soups, stews, and curries
- 10 snacks, sauces, or sides

Avoid rare ingredients in the MVP unless they are useful for testing substitutions.

## Implementation Milestones

1. Create corpus JSON schemas.
2. Add 10 recipes and 10 substitutions manually.
3. Build SQLite ingestion.
4. Add sqlite-vec chunk storage.
5. Implement ingredient matching.
6. Implement substitution lookup.
7. Expand to 100 recipes and 50 substitutions.
8. Add evaluation questions and expected answers.

## Evaluation Questions

Use these before expanding the corpus:

```text
I have eggs, rice, soy sauce, onion, and frozen peas. What can I make?
I have flour, milk, egg, sugar, and butter. What breakfast recipes can I make?
I do not have buttermilk for pancakes. What can I use?
I do not have tomato paste for curry. What can I use?
I have pasta, canned tomatoes, garlic, and olive oil. What can I make?
```

If PantryParse answers these well, the corpus design is probably working.
