from __future__ import annotations

import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RECIPES_DIR = ROOT / "corpus" / "recipes"
SUBSTITUTIONS_DIR = ROOT / "corpus" / "substitutions"
INGREDIENTS_PATH = ROOT / "corpus" / "ingredients" / "canonical_ingredients.json"


def slugify(value: str) -> str:
    return (
        value.lower()
        .replace("&", "and")
        .replace("/", " ")
        .replace("-", " ")
        .replace("'", "")
        .replace(",", "")
        .replace("  ", " ")
        .strip()
        .replace(" ", "_")
    )


def ingredient(raw: str, name: str, quantity: float | None, unit: str | None = None) -> dict:
    return {
        "raw": raw,
        "name": name,
        "quantity": quantity,
        "unit": unit,
        "optional": False,
    }


RECIPES = [
    # Indian
    ("Indian", "cooking", "Chana Masala", "Chickpeas simmered with tomato, onion, ginger, and warm spices.", ["chickpeas", "tomato", "onion", "garlic", "ginger", "cumin", "coriander powder", "garam masala"], 35),
    ("Indian", "cooking", "Aloo Gobi", "Potatoes and cauliflower cooked with turmeric, cumin, and ginger.", ["potato", "cauliflower", "onion", "tomato", "ginger", "turmeric", "cumin", "vegetable oil"], 35),
    ("Indian", "cooking", "Vegetable Pulao", "Fragrant rice cooked with mixed vegetables and whole spices.", ["basmati rice", "mixed vegetables", "onion", "garlic", "ginger", "cumin", "bay leaf", "vegetable oil"], 35),
    ("Indian", "cooking", "Dal Tadka", "Yellow lentils finished with cumin, garlic, and chili.", ["yellow lentils", "onion", "tomato", "garlic", "cumin", "turmeric", "ghee", "cilantro"], 40),
    ("Indian", "cooking", "Paneer Butter Masala", "Paneer cubes simmered in a creamy tomato sauce.", ["paneer", "tomato", "onion", "garlic", "ginger", "butter", "heavy cream", "garam masala"], 40),
    ("Indian", "cooking", "Egg Curry", "Boiled eggs in a spiced onion tomato gravy.", ["egg", "onion", "tomato", "garlic", "ginger", "turmeric", "cumin", "garam masala"], 35),
    ("Indian", "cooking", "Lemon Rice", "Rice tossed with lemon juice, turmeric, peanuts, and curry leaves.", ["cooked rice", "lemon juice", "peanuts", "turmeric", "mustard seeds", "curry leaves", "vegetable oil", "salt"], 20),
    ("Indian", "cooking", "Rajma Masala", "Kidney beans cooked in a thick spiced tomato gravy.", ["kidney beans", "onion", "tomato", "garlic", "ginger", "cumin", "coriander powder", "garam masala"], 45),
    ("Indian", "baking", "Naan Bread", "Soft oven-baked flatbread made with yogurt and flour.", ["all-purpose flour", "plain yogurt", "baking powder", "sugar", "salt", "vegetable oil", "water"], 75),
    ("Indian", "baking", "Masala Biscuits", "Savory spiced biscuits with cumin and cilantro.", ["all-purpose flour", "butter", "baking powder", "salt", "cumin", "cilantro", "milk"], 35),
    ("Indian", "baking", "Cardamom Tea Cake", "Simple tea cake flavored with cardamom and vanilla.", ["all-purpose flour", "sugar", "egg", "milk", "butter", "baking powder", "cardamom", "vanilla extract"], 55),
    ("Indian", "baking", "Baked Samosa Puffs", "Flaky baked puffs filled with spiced potato and peas.", ["puff pastry", "potato", "peas", "onion", "cumin", "garam masala", "vegetable oil"], 50),
    ("Indian", "grill", "Tandoori Chicken Skewers", "Yogurt-marinated chicken grilled with tandoori spices.", ["chicken", "plain yogurt", "lemon juice", "garlic", "ginger", "paprika", "garam masala", "vegetable oil"], 40),
    ("Indian", "grill", "Paneer Tikka Skewers", "Paneer and peppers grilled in a spiced yogurt marinade.", ["paneer", "bell pepper", "onion", "plain yogurt", "lemon juice", "garam masala", "paprika", "vegetable oil"], 35),
    ("Indian", "grill", "Grilled Masala Corn", "Corn grilled and rubbed with lime, chili, and spices.", ["corn", "lime juice", "butter", "chili powder", "cumin", "salt", "cilantro"], 20),
    ("Indian", "grill", "Seekh Kebab Patties", "Spiced ground meat patties grilled until browned.", ["ground meat", "onion", "garlic", "ginger", "cilantro", "cumin", "garam masala", "salt"], 35),
    ("Indian", "no cooking", "Kachumber Salad", "Fresh cucumber, tomato, onion, and lemon salad.", ["cucumber", "tomato", "onion", "lemon juice", "cilantro", "salt", "black pepper"], 15),
    ("Indian", "no cooking", "Mango Lassi", "Creamy mango yogurt drink with cardamom.", ["mango", "plain yogurt", "milk", "sugar", "cardamom"], 10),
    ("Indian", "no cooking", "Cucumber Raita", "Cooling yogurt side with cucumber and cumin.", ["plain yogurt", "cucumber", "cumin", "salt", "cilantro"], 10),
    ("Indian", "no cooking", "Sprouted Moong Salad", "Crunchy sprouted lentil salad with lemon and herbs.", ["sprouted mung beans", "cucumber", "tomato", "onion", "lemon juice", "cilantro", "salt"], 15),
    # Mediterranean
    ("Mediterranean", "cooking", "Greek Chickpea Stew", "Chickpeas simmered with tomatoes, spinach, and oregano.", ["chickpeas", "tomato", "spinach", "onion", "garlic", "olive oil", "oregano", "vegetable broth"], 35),
    ("Mediterranean", "cooking", "Shakshuka", "Eggs poached in a spiced tomato pepper sauce.", ["egg", "tomato", "bell pepper", "onion", "garlic", "cumin", "paprika", "olive oil"], 30),
    ("Mediterranean", "cooking", "Lentil Soup", "Lentils cooked with vegetables, cumin, and lemon.", ["brown lentils", "carrot", "celery", "onion", "garlic", "cumin", "vegetable broth", "lemon juice"], 45),
    ("Mediterranean", "cooking", "Spinach Feta Rice", "Rice cooked with spinach, feta, lemon, and dill.", ["rice", "spinach", "feta cheese", "onion", "garlic", "lemon juice", "dill", "olive oil"], 30),
    ("Mediterranean", "cooking", "Tomato Orzo", "Orzo simmered with tomatoes, garlic, and herbs.", ["orzo", "tomato", "garlic", "onion", "olive oil", "oregano", "vegetable broth", "parmesan cheese"], 30),
    ("Mediterranean", "baking", "Pita Bread", "Soft baked pita rounds for dips and sandwiches.", ["all-purpose flour", "yeast", "sugar", "salt", "olive oil", "water"], 95),
    ("Mediterranean", "baking", "Olive Oil Lemon Cake", "Moist lemon cake made with olive oil.", ["all-purpose flour", "sugar", "egg", "olive oil", "lemon juice", "baking powder", "plain yogurt"], 55),
    ("Mediterranean", "baking", "Spinach Feta Hand Pies", "Baked pastry pockets filled with spinach and feta.", ["puff pastry", "spinach", "feta cheese", "egg", "onion", "garlic", "olive oil"], 50),
    ("Mediterranean", "baking", "Herb Focaccia", "Olive oil bread topped with rosemary and salt.", ["all-purpose flour", "yeast", "olive oil", "water", "salt", "rosemary"], 120),
    ("Mediterranean", "baking", "Tahini Cookies", "Nutty cookies made with tahini and sesame.", ["all-purpose flour", "tahini", "sugar", "egg", "baking powder", "sesame seeds", "salt"], 35),
    ("Mediterranean", "grill", "Chicken Souvlaki", "Lemon oregano chicken skewers grilled until tender.", ["chicken", "lemon juice", "garlic", "oregano", "olive oil", "plain yogurt", "salt"], 35),
    ("Mediterranean", "grill", "Grilled Halloumi Skewers", "Halloumi and vegetables grilled with herbs.", ["halloumi cheese", "zucchini", "bell pepper", "red onion", "olive oil", "oregano", "lemon juice"], 25),
    ("Mediterranean", "grill", "Lamb Kofta", "Ground lamb patties with cumin, parsley, and garlic.", ["ground lamb", "onion", "garlic", "parsley", "cumin", "paprika", "salt"], 35),
    ("Mediterranean", "grill", "Grilled Eggplant with Tahini", "Charred eggplant topped with tahini lemon sauce.", ["eggplant", "tahini", "lemon juice", "garlic", "olive oil", "parsley", "salt"], 25),
    ("Mediterranean", "grill", "Grilled Shrimp with Garlic", "Shrimp grilled with garlic, lemon, and olive oil.", ["shrimp", "garlic", "lemon juice", "olive oil", "parsley", "paprika", "salt"], 20),
    ("Mediterranean", "no cooking", "Hummus Bowl", "Chickpeas blended with tahini, lemon, and garlic.", ["chickpeas", "tahini", "lemon juice", "garlic", "olive oil", "cumin", "salt"], 15),
    ("Mediterranean", "no cooking", "Greek Salad", "Tomatoes, cucumber, olives, and feta with olive oil.", ["cucumber", "tomato", "red onion", "feta cheese", "olives", "olive oil", "lemon juice", "oregano"], 15),
    ("Mediterranean", "no cooking", "Tzatziki", "Yogurt cucumber sauce with garlic and dill.", ["plain yogurt", "cucumber", "garlic", "lemon juice", "dill", "olive oil", "salt"], 10),
    ("Mediterranean", "no cooking", "White Bean Tuna Salad", "No-cook salad with beans, tuna, herbs, and lemon.", ["white beans", "canned tuna", "red onion", "parsley", "lemon juice", "olive oil", "black pepper"], 15),
    ("Mediterranean", "no cooking", "Tabbouleh Couscous Salad", "Fresh parsley salad with couscous, tomato, and lemon.", ["couscous", "parsley", "tomato", "cucumber", "lemon juice", "olive oil", "mint"], 20),
    # Mexican
    ("Mexican", "cooking", "Black Bean Tacos", "Warm tortillas filled with seasoned black beans.", ["black beans", "tortilla", "onion", "garlic", "cumin", "chili powder", "lime juice", "cilantro"], 25),
    ("Mexican", "cooking", "Chicken Enchilada Skillet", "Chicken, tortillas, and sauce cooked in one pan.", ["chicken", "tortilla", "tomato sauce", "onion", "garlic", "chili powder", "cheddar cheese", "cumin"], 35),
    ("Mexican", "cooking", "Mexican Rice", "Tomato-seasoned rice with onion, garlic, and cumin.", ["rice", "tomato sauce", "onion", "garlic", "cumin", "vegetable broth", "vegetable oil"], 30),
    ("Mexican", "cooking", "Pinto Bean Soup", "Pinto beans simmered with tomato, cumin, and chili.", ["pinto beans", "tomato", "onion", "garlic", "cumin", "chili powder", "vegetable broth", "lime juice"], 40),
    ("Mexican", "cooking", "Breakfast Migas", "Eggs scrambled with tortilla strips, tomato, and cheese.", ["egg", "tortilla chips", "tomato", "onion", "jalapeno", "cheddar cheese", "cilantro"], 20),
    ("Mexican", "cooking", "Chicken Tortilla Soup", "Tomato broth soup with chicken, corn, beans, and tortilla chips.", ["chicken", "tomato", "corn", "black beans", "onion", "garlic", "chili powder", "chicken broth"], 40),
    ("Mexican", "baking", "Cornbread Muffins", "Tender cornmeal muffins with a little sweetness.", ["cornmeal", "all-purpose flour", "sugar", "egg", "milk", "baking powder", "vegetable oil"], 30),
    ("Mexican", "baking", "Baked Chicken Taquitos", "Rolled tortillas filled with chicken and cheese.", ["tortilla", "chicken", "cheddar cheese", "cream cheese", "chili powder", "cumin", "lime juice"], 35),
    ("Mexican", "baking", "Tres Leches Cake", "Sponge cake soaked with three milks.", ["all-purpose flour", "sugar", "egg", "milk", "evaporated milk", "sweetened condensed milk", "baking powder", "vanilla extract"], 75),
    ("Mexican", "baking", "Baked Churro Bites", "Cinnamon sugar baked dough bites.", ["all-purpose flour", "butter", "egg", "sugar", "cinnamon", "water", "salt"], 35),
    ("Mexican", "grill", "Carne Asada", "Citrus garlic marinated steak grilled hot and fast.", ["steak", "lime juice", "orange juice", "garlic", "cilantro", "cumin", "vegetable oil"], 35),
    ("Mexican", "grill", "Grilled Fish Tacos", "Grilled fish with cabbage, lime, and tortillas.", ["white fish", "tortilla", "cabbage", "lime juice", "chili powder", "cumin", "plain yogurt"], 30),
    ("Mexican", "grill", "Grilled Street Corn", "Corn grilled and topped with creamy chili lime sauce.", ["corn", "mayonnaise", "lime juice", "chili powder", "cotija cheese", "cilantro"], 25),
    ("Mexican", "grill", "Chicken Fajita Skewers", "Chicken, peppers, and onions grilled with fajita spices.", ["chicken", "bell pepper", "onion", "lime juice", "cumin", "chili powder", "vegetable oil"], 30),
    ("Mexican", "grill", "Grilled Shrimp Tostadas", "Grilled shrimp served on crisp tostadas with slaw.", ["shrimp", "tostada shells", "cabbage", "lime juice", "chili powder", "avocado", "cilantro"], 25),
    ("Mexican", "no cooking", "Guacamole", "Mashed avocado with lime, onion, tomato, and cilantro.", ["avocado", "lime juice", "red onion", "tomato", "cilantro", "salt"], 10),
    ("Mexican", "no cooking", "Fresh Pico de Gallo", "Fresh tomato salsa with onion, cilantro, and lime.", ["tomato", "onion", "jalapeno", "cilantro", "lime juice", "salt"], 10),
    ("Mexican", "no cooking", "Black Bean Corn Salad", "No-cook salad with beans, corn, peppers, and lime.", ["black beans", "corn", "bell pepper", "red onion", "lime juice", "cilantro", "cumin"], 15),
    ("Mexican", "no cooking", "Avocado Tuna Tostadas", "No-cook tuna and avocado tostadas.", ["canned tuna", "avocado", "tostada shells", "lime juice", "cilantro", "red onion"], 15),
    ("Mexican", "no cooking", "Mango Salsa", "Sweet and spicy salsa with mango, lime, and jalapeno.", ["mango", "red onion", "jalapeno", "lime juice", "cilantro", "salt"], 10),
    # American
    ("American", "cooking", "Turkey Chili", "Ground turkey chili with beans, tomato, and spices.", ["ground turkey", "kidney beans", "tomato", "onion", "garlic", "chili powder", "cumin", "chicken broth"], 45),
    ("American", "cooking", "Mac and Cheese", "Creamy stovetop macaroni with cheddar cheese.", ["macaroni", "cheddar cheese", "milk", "butter", "all-purpose flour", "mustard", "salt"], 25),
    ("American", "cooking", "Chicken Noodle Soup", "Classic soup with chicken, noodles, carrots, and celery.", ["chicken", "egg noodles", "carrot", "celery", "onion", "garlic", "chicken broth", "parsley"], 40),
    ("American", "cooking", "Sloppy Joes", "Sweet and savory ground beef sandwich filling.", ["ground beef", "onion", "tomato sauce", "ketchup", "mustard", "brown sugar", "worcestershire sauce"], 25),
    ("American", "cooking", "Breakfast Scramble", "Egg scramble with potatoes, peppers, and cheese.", ["egg", "potato", "bell pepper", "onion", "cheddar cheese", "butter", "salt"], 25),
    ("American", "baking", "Basic Vanilla Cake", "Simple vanilla cake made with flour, sugar, butter, eggs, milk, and vanilla extract.", ["all-purpose flour", "sugar", "unsalted butter", "egg", "milk", "vanilla extract", "baking powder", "salt"], 55),
    ("American", "baking", "Basic Chocolate Cake", "Moist chocolate cake made with cocoa, milk, eggs, and oil.", ["all-purpose flour", "sugar", "unsweetened cocoa powder", "egg", "milk", "vegetable oil", "baking powder", "baking soda", "vanilla extract"], 60),
    ("American", "baking", "Banana Bread", "Moist banana loaf with simple pantry staples.", ["banana", "all-purpose flour", "sugar", "egg", "butter", "baking soda", "vanilla extract", "salt"], 70),
    ("American", "baking", "Blueberry Muffins", "Soft muffins with blueberries and vanilla.", ["all-purpose flour", "blueberries", "sugar", "egg", "milk", "butter", "baking powder", "vanilla extract"], 35),
    ("American", "baking", "Apple Crisp", "Baked apples topped with oats, butter, and cinnamon.", ["apple", "oats", "brown sugar", "butter", "cinnamon", "all-purpose flour", "lemon juice"], 50),
    ("American", "baking", "Chocolate Chip Cookies", "Classic cookies with butter, sugar, and chocolate chips.", ["all-purpose flour", "butter", "brown sugar", "sugar", "egg", "chocolate chips", "baking soda", "vanilla extract"], 30),
    ("American", "grill", "Classic Burgers", "Grilled beef burgers with simple seasoning.", ["ground beef", "burger buns", "cheddar cheese", "lettuce", "tomato", "onion", "salt", "black pepper"], 25),
    ("American", "grill", "BBQ Chicken", "Grilled chicken brushed with barbecue sauce.", ["chicken", "barbecue sauce", "garlic powder", "paprika", "salt", "black pepper", "vegetable oil"], 35),
    ("American", "grill", "Grilled Veggie Skewers", "Colorful vegetables grilled with olive oil and herbs.", ["zucchini", "bell pepper", "red onion", "mushrooms", "olive oil", "garlic", "oregano"], 25),
    ("American", "grill", "Grilled Salmon", "Salmon fillets grilled with lemon and herbs.", ["salmon", "lemon juice", "olive oil", "garlic", "dill", "salt", "black pepper"], 25),
    ("American", "no cooking", "Chicken Salad Sandwich", "No-cook chicken salad with celery and mayonnaise.", ["cooked chicken", "mayonnaise", "celery", "red onion", "mustard", "bread", "black pepper"], 15),
    ("American", "no cooking", "Peanut Butter Banana Toast", "Toast topped with peanut butter, banana, and honey.", ["bread", "peanut butter", "banana", "honey", "cinnamon"], 10),
    ("American", "no cooking", "Tuna Salad Lettuce Cups", "Tuna salad served in lettuce leaves.", ["canned tuna", "mayonnaise", "celery", "lemon juice", "lettuce", "black pepper"], 10),
    ("American", "no cooking", "Yogurt Parfait", "Layered yogurt, fruit, oats, and honey.", ["plain yogurt", "berries", "oats", "honey", "cinnamon"], 10),
    ("American", "no cooking", "Apple Cheddar Snack Plate", "Apples, cheddar, nuts, and crackers.", ["apple", "cheddar cheese", "crackers", "almonds", "honey"], 10),
    # Italian
    ("Italian", "cooking", "Tomato Basil Pasta", "Pasta tossed with tomato, garlic, basil, and olive oil.", ["pasta", "tomato", "garlic", "basil", "olive oil", "parmesan cheese", "salt"], 25),
    ("Italian", "cooking", "Minestrone Soup", "Vegetable bean soup with pasta and herbs.", ["white beans", "pasta", "carrot", "celery", "onion", "tomato", "vegetable broth", "oregano"], 45),
    ("Italian", "cooking", "Mushroom Risotto", "Creamy rice with mushrooms, broth, and parmesan.", ["arborio rice", "mushrooms", "onion", "garlic", "vegetable broth", "parmesan cheese", "butter"], 40),
    ("Italian", "cooking", "Pasta Primavera", "Pasta with vegetables, garlic, and parmesan.", ["pasta", "zucchini", "bell pepper", "peas", "garlic", "olive oil", "parmesan cheese"], 30),
    ("Italian", "cooking", "Eggplant Caponata", "Sweet and tangy eggplant with tomato and olives.", ["eggplant", "tomato", "onion", "olives", "capers", "vinegar", "olive oil"], 40),
    ("Italian", "baking", "Margherita Pizza", "Baked pizza with tomato, mozzarella, and basil.", ["pizza dough", "tomato sauce", "mozzarella cheese", "basil", "olive oil", "salt"], 35),
    ("Italian", "baking", "Garlic Bread", "Toasted bread with garlic butter and parsley.", ["bread", "butter", "garlic", "parsley", "parmesan cheese"], 20),
    ("Italian", "baking", "Baked Ziti", "Pasta baked with tomato sauce, ricotta, and mozzarella.", ["ziti pasta", "tomato sauce", "ricotta cheese", "mozzarella cheese", "parmesan cheese", "basil"], 50),
    ("Italian", "baking", "Focaccia Barese", "Tomato and olive topped focaccia.", ["all-purpose flour", "yeast", "olive oil", "tomato", "olives", "salt", "water"], 120),
    ("Italian", "baking", "Almond Biscotti", "Crunchy almond cookies baked twice.", ["all-purpose flour", "almonds", "sugar", "egg", "baking powder", "vanilla extract", "salt"], 55),
    ("Italian", "grill", "Grilled Chicken Caprese", "Grilled chicken topped with tomato, mozzarella, and basil.", ["chicken", "tomato", "mozzarella cheese", "basil", "olive oil", "balsamic vinegar", "salt"], 30),
    ("Italian", "grill", "Grilled Pesto Shrimp", "Shrimp grilled with basil pesto and lemon.", ["shrimp", "basil pesto", "lemon juice", "olive oil", "garlic", "salt"], 20),
    ("Italian", "grill", "Grilled Vegetable Panini", "Grilled vegetables layered with mozzarella in bread.", ["bread", "zucchini", "bell pepper", "eggplant", "mozzarella cheese", "olive oil", "basil pesto"], 25),
    ("Italian", "grill", "Italian Sausage Skewers", "Sausage, peppers, and onions grilled on skewers.", ["italian sausage", "bell pepper", "onion", "olive oil", "oregano", "garlic"], 30),
    ("Italian", "grill", "Grilled Polenta", "Slices of polenta grilled and topped with tomato.", ["polenta", "tomato", "basil", "olive oil", "parmesan cheese", "salt"], 25),
    ("Italian", "no cooking", "Caprese Salad", "Tomato, mozzarella, basil, and olive oil.", ["tomato", "mozzarella cheese", "basil", "olive oil", "balsamic vinegar", "salt"], 10),
    ("Italian", "no cooking", "Antipasto Plate", "Cheese, olives, vegetables, and cured meat.", ["mozzarella cheese", "olives", "roasted red pepper", "salami", "crackers", "olive oil"], 10),
    ("Italian", "no cooking", "White Bean Bruschetta", "White beans mashed with garlic, lemon, and herbs.", ["white beans", "bread", "garlic", "lemon juice", "olive oil", "parsley"], 15),
    ("Italian", "no cooking", "Pesto Pasta Salad", "No-cook pasta salad using prepared pasta and pesto.", ["cooked pasta", "basil pesto", "cherry tomato", "mozzarella cheese", "olive oil", "black pepper"], 15),
    ("Italian", "no cooking", "Ricotta Honey Toast", "Bread topped with ricotta, honey, and lemon.", ["bread", "ricotta cheese", "honey", "lemon zest", "black pepper"], 10),
]


SUBSTITUTIONS = [
    ("egg", "baking", [("unsweetened applesauce", "1 egg = 1/4 cup unsweetened applesauce"), ("plain yogurt", "1 egg = 1/4 cup plain yogurt"), ("mashed banana", "1 egg = 1/4 cup mashed banana")]),
    ("milk", "baking", [("water plus butter", "1 cup milk = 1 cup water plus 1.5 teaspoons butter"), ("plain yogurt thinned with water", "1 cup milk = 3/4 cup yogurt plus 1/4 cup water"), ("evaporated milk diluted with water", "1 cup milk = 1/2 cup evaporated milk plus 1/2 cup water")]),
    ("unsalted butter", "baking", [("vegetable oil", "1 cup butter = 3/4 cup vegetable oil"), ("margarine", "1 cup butter = 1 cup margarine"), ("coconut oil", "1 cup butter = 1 cup coconut oil")]),
    ("baking powder", "baking", [("baking soda plus lemon juice", "1 teaspoon baking powder = 1/4 teaspoon baking soda plus 1/2 teaspoon lemon juice"), ("baking soda plus vinegar", "1 teaspoon baking powder = 1/4 teaspoon baking soda plus 1/2 teaspoon vinegar"), ("baking soda plus cream of tartar", "1 teaspoon baking powder = 1/4 teaspoon baking soda plus 1/2 teaspoon cream of tartar")]),
    ("all-purpose flour", "baking", [("whole wheat flour", "1 cup all-purpose flour = 1 cup whole wheat flour for sturdy baked goods"), ("cake flour", "1 cup all-purpose flour = 1 cup plus 2 tablespoons cake flour"), ("gluten-free flour blend", "1 cup all-purpose flour = 1 cup 1:1 gluten-free flour blend")]),
    ("sugar", "baking", [("brown sugar", "1 cup sugar = 1 cup brown sugar"), ("honey", "1 cup sugar = 3/4 cup honey and reduce liquid slightly"), ("maple syrup", "1 cup sugar = 3/4 cup maple syrup and reduce liquid slightly")]),
    ("brown sugar", "baking", [("white sugar plus molasses", "1 cup brown sugar = 1 cup sugar plus 1 tablespoon molasses"), ("white sugar", "1 cup brown sugar = 1 cup white sugar"), ("coconut sugar", "1 cup brown sugar = 1 cup coconut sugar")]),
    ("baking soda", "baking", [("baking powder", "1 teaspoon baking soda = 3 teaspoons baking powder and reduce salt"), ("potassium bicarbonate", "1 teaspoon baking soda = 1 teaspoon potassium bicarbonate"), ("self-rising flour adjustment", "Use self-rising flour and omit baking soda where appropriate")]),
    ("plain yogurt", "baking", [("sour cream", "1 cup yogurt = 1 cup sour cream"), ("buttermilk", "1 cup yogurt = 1 cup buttermilk with less liquid elsewhere"), ("milk plus lemon juice", "1 cup yogurt = 1 cup milk plus 1 tablespoon lemon juice for some batters")]),
    ("heavy cream", "cooking", [("milk plus butter", "1 cup heavy cream = 3/4 cup milk plus 1/4 cup melted butter"), ("half-and-half", "1 cup heavy cream = 1 cup half-and-half for lighter sauces"), ("evaporated milk", "1 cup heavy cream = 1 cup evaporated milk")]),
    ("sour cream", "cooking", [("plain yogurt", "1 cup sour cream = 1 cup plain yogurt"), ("greek yogurt", "1 cup sour cream = 1 cup greek yogurt"), ("cream cheese thinned with milk", "1 cup sour cream = 3/4 cup cream cheese plus milk to thin")]),
    ("tomato paste", "cooking", [("tomato sauce reduced", "1 tablespoon tomato paste = 3 tablespoons tomato sauce reduced"), ("ketchup", "1 tablespoon tomato paste = 1 tablespoon ketchup in casual recipes"), ("canned tomatoes reduced", "1 tablespoon tomato paste = 1/4 cup canned tomatoes cooked down")]),
    ("tomato sauce", "cooking", [("crushed tomatoes", "1 cup tomato sauce = 1 cup crushed tomatoes blended"), ("tomato paste plus water", "1 cup tomato sauce = 1/2 cup tomato paste plus 1/2 cup water"), ("canned tomatoes", "1 cup tomato sauce = 1 cup canned tomatoes simmered and blended")]),
    ("canned tomatoes", "cooking", [("fresh tomatoes", "1 cup canned tomatoes = 1 cup chopped fresh tomatoes cooked down"), ("tomato sauce", "1 cup canned tomatoes = 1 cup tomato sauce"), ("tomato paste plus water", "1 cup canned tomatoes = 1/3 cup tomato paste plus 2/3 cup water")]),
    ("garlic", "cooking", [("garlic powder", "1 clove garlic = 1/4 teaspoon garlic powder"), ("shallot", "1 clove garlic = 1 tablespoon minced shallot"), ("onion powder", "1 clove garlic = 1/4 teaspoon onion powder")]),
    ("onion", "cooking", [("shallot", "1 medium onion = 3 large shallots"), ("onion powder", "1 medium onion = 1 tablespoon onion powder"), ("leek", "1 medium onion = 1 cup sliced leek")]),
    ("ginger", "cooking", [("ground ginger", "1 tablespoon fresh ginger = 1/4 teaspoon ground ginger"), ("galangal", "1 tablespoon ginger = 1 tablespoon galangal"), ("ginger paste", "1 tablespoon fresh ginger = 1 tablespoon ginger paste")]),
    ("bell pepper", "cooking", [("zucchini", "1 cup bell pepper = 1 cup chopped zucchini"), ("mushrooms", "1 cup bell pepper = 1 cup sliced mushrooms"), ("carrot plus celery", "1 cup bell pepper = 1/2 cup diced carrot plus 1/2 cup diced celery")]),
    ("lemon juice", "cooking", [("lime juice", "1 tablespoon lemon juice = 1 tablespoon lime juice"), ("vinegar", "1 tablespoon lemon juice = 1/2 to 1 tablespoon vinegar"), ("citric acid solution", "1 tablespoon lemon juice = small pinch citric acid dissolved in water")]),
    ("lime juice", "cooking", [("lemon juice", "1 tablespoon lime juice = 1 tablespoon lemon juice"), ("vinegar", "1 tablespoon lime juice = 1/2 to 1 tablespoon vinegar"), ("orange juice plus vinegar", "1 tablespoon lime juice = 1 tablespoon orange juice plus a splash vinegar")]),
    ("vinegar", "cooking", [("lemon juice", "1 tablespoon vinegar = 1 tablespoon lemon juice"), ("lime juice", "1 tablespoon vinegar = 1 tablespoon lime juice"), ("white wine vinegar", "1 tablespoon vinegar = 1 tablespoon white wine vinegar")]),
    ("soy sauce", "cooking", [("tamari", "1 tablespoon soy sauce = 1 tablespoon tamari"), ("coconut aminos", "1 tablespoon soy sauce = 1 tablespoon coconut aminos"), ("worcestershire sauce", "1 tablespoon soy sauce = 1/2 tablespoon worcestershire plus water")]),
    ("worcestershire sauce", "cooking", [("soy sauce plus vinegar", "1 tablespoon worcestershire = 2 teaspoons soy sauce plus 1 teaspoon vinegar"), ("steak sauce", "1 tablespoon worcestershire = 1 tablespoon steak sauce"), ("fish sauce", "1 tablespoon worcestershire = 1 teaspoon fish sauce plus water")]),
    ("mustard", "cooking", [("mustard powder", "1 tablespoon mustard = 1 teaspoon mustard powder plus water"), ("mayonnaise", "1 tablespoon mustard = 1 tablespoon mayonnaise for creaminess"), ("horseradish", "1 tablespoon mustard = 1 teaspoon horseradish for heat")]),
    ("mayonnaise", "no cooking", [("plain yogurt", "1 cup mayonnaise = 1 cup plain yogurt"), ("sour cream", "1 cup mayonnaise = 1 cup sour cream"), ("mashed avocado", "1 cup mayonnaise = 1 cup mashed avocado")]),
    ("cornstarch", "cooking", [("all-purpose flour", "1 tablespoon cornstarch = 2 tablespoons flour"), ("arrowroot powder", "1 tablespoon cornstarch = 1 tablespoon arrowroot"), ("potato starch", "1 tablespoon cornstarch = 1 tablespoon potato starch")]),
    ("breadcrumbs", "cooking", [("crushed crackers", "1 cup breadcrumbs = 1 cup crushed crackers"), ("oats", "1 cup breadcrumbs = 1 cup quick oats for binding"), ("panko", "1 cup breadcrumbs = 1 cup panko")]),
    ("rice", "cooking", [("quinoa", "1 cup rice = 1 cup quinoa cooked separately"), ("couscous", "1 cup rice = 1 cup couscous for quick dishes"), ("orzo", "1 cup rice = 1 cup orzo in pilafs")]),
    ("pasta", "cooking", [("rice noodles", "1 cup pasta = 1 cup rice noodles"), ("orzo", "1 cup pasta = 1 cup orzo"), ("zucchini noodles", "1 cup pasta = 1 cup zucchini noodles")]),
    ("chicken broth", "cooking", [("vegetable broth", "1 cup chicken broth = 1 cup vegetable broth"), ("water plus bouillon", "1 cup chicken broth = 1 cup water plus bouillon"), ("water plus soy sauce", "1 cup chicken broth = 1 cup water plus 1 teaspoon soy sauce")]),
    ("vegetable broth", "cooking", [("chicken broth", "1 cup vegetable broth = 1 cup chicken broth"), ("water plus bouillon", "1 cup vegetable broth = 1 cup water plus bouillon"), ("water plus herbs", "1 cup vegetable broth = water simmered with herbs and aromatics")]),
    ("coconut milk", "cooking", [("heavy cream", "1 cup coconut milk = 1 cup heavy cream"), ("evaporated milk", "1 cup coconut milk = 1 cup evaporated milk"), ("milk plus cream", "1 cup coconut milk = 3/4 cup milk plus 1/4 cup cream")]),
    ("peanut butter", "no cooking", [("almond butter", "1 tablespoon peanut butter = 1 tablespoon almond butter"), ("tahini", "1 tablespoon peanut butter = 1 tablespoon tahini"), ("sunflower seed butter", "1 tablespoon peanut butter = 1 tablespoon sunflower seed butter")]),
    ("tahini", "no cooking", [("peanut butter", "1 tablespoon tahini = 1 tablespoon peanut butter"), ("almond butter", "1 tablespoon tahini = 1 tablespoon almond butter"), ("sesame oil plus yogurt", "1 tablespoon tahini = yogurt plus a few drops sesame oil")]),
    ("chili powder", "cooking", [("paprika plus cumin", "1 teaspoon chili powder = 1/2 teaspoon paprika plus 1/2 teaspoon cumin"), ("cayenne plus paprika", "1 teaspoon chili powder = paprika plus a pinch cayenne"), ("taco seasoning", "1 teaspoon chili powder = 1 teaspoon taco seasoning")]),
    ("cumin", "cooking", [("ground coriander", "1 teaspoon cumin = 1 teaspoon ground coriander"), ("caraway seeds", "1 teaspoon cumin = 1/2 teaspoon caraway"), ("chili powder", "1 teaspoon cumin = 1 teaspoon chili powder in Mexican dishes")]),
    ("paprika", "cooking", [("chili powder", "1 teaspoon paprika = 1 teaspoon chili powder for spicier dishes"), ("cayenne", "1 teaspoon paprika = small pinch cayenne for heat"), ("smoked paprika", "1 teaspoon paprika = 1 teaspoon smoked paprika")]),
    ("oregano", "cooking", [("italian seasoning", "1 teaspoon oregano = 1 teaspoon italian seasoning"), ("thyme", "1 teaspoon oregano = 1 teaspoon thyme"), ("marjoram", "1 teaspoon oregano = 1 teaspoon marjoram")]),
    ("basil", "cooking", [("oregano", "1 tablespoon fresh basil = 1 teaspoon oregano in sauces"), ("italian seasoning", "1 tablespoon fresh basil = 1 teaspoon italian seasoning"), ("parsley", "1 tablespoon fresh basil = 1 tablespoon parsley for freshness")]),
    ("cilantro", "no cooking", [("parsley", "1 tablespoon cilantro = 1 tablespoon parsley"), ("mint", "1 tablespoon cilantro = 1 tablespoon mint in salads"), ("basil", "1 tablespoon cilantro = 1 tablespoon basil")]),
    ("feta cheese", "no cooking", [("goat cheese", "1 cup feta = 1 cup goat cheese"), ("ricotta salata", "1 cup feta = 1 cup ricotta salata"), ("cotija cheese", "1 cup feta = 1 cup cotija")]),
    ("mozzarella cheese", "cooking", [("provolone cheese", "1 cup mozzarella = 1 cup provolone"), ("monterey jack cheese", "1 cup mozzarella = 1 cup monterey jack"), ("cheddar cheese", "1 cup mozzarella = 1 cup mild cheddar")]),
    ("cheddar cheese", "cooking", [("monterey jack cheese", "1 cup cheddar = 1 cup monterey jack"), ("colby cheese", "1 cup cheddar = 1 cup colby"), ("mozzarella cheese", "1 cup cheddar = 1 cup mozzarella for melt")]),
    ("paneer", "cooking", [("firm tofu", "1 cup paneer = 1 cup firm tofu"), ("halloumi cheese", "1 cup paneer = 1 cup halloumi"), ("queso fresco", "1 cup paneer = 1 cup queso fresco")]),
    ("chickpeas", "cooking", [("white beans", "1 cup chickpeas = 1 cup white beans"), ("black beans", "1 cup chickpeas = 1 cup black beans"), ("lentils", "1 cup chickpeas = 1 cup cooked lentils")]),
    ("black beans", "cooking", [("pinto beans", "1 cup black beans = 1 cup pinto beans"), ("kidney beans", "1 cup black beans = 1 cup kidney beans"), ("chickpeas", "1 cup black beans = 1 cup chickpeas")]),
    ("olive oil", "cooking", [("vegetable oil", "1 tablespoon olive oil = 1 tablespoon vegetable oil"), ("canola oil", "1 tablespoon olive oil = 1 tablespoon canola oil"), ("butter", "1 tablespoon olive oil = 1 tablespoon melted butter")]),
    ("vegetable oil", "cooking", [("canola oil", "1 tablespoon vegetable oil = 1 tablespoon canola oil"), ("olive oil", "1 tablespoon vegetable oil = 1 tablespoon olive oil"), ("melted butter", "1 tablespoon vegetable oil = 1 tablespoon melted butter")]),
    ("honey", "no cooking", [("maple syrup", "1 tablespoon honey = 1 tablespoon maple syrup"), ("sugar syrup", "1 tablespoon honey = 1 tablespoon simple syrup"), ("agave nectar", "1 tablespoon honey = 1 tablespoon agave nectar")]),
    ("yeast", "baking", [("baking powder", "Yeast cannot be directly replaced, but use baking powder for quick breads"), ("sourdough starter", "Use sourdough starter with recipe adjustments"), ("self-rising flour", "Use self-rising flour for biscuit-style recipes")]),
    ("cream cheese", "cooking", [("ricotta cheese", "1 cup cream cheese = 1 cup ricotta blended smooth"), ("plain yogurt strained", "1 cup cream cheese = 1 cup thick strained yogurt"), ("sour cream", "1 cup cream cheese = 1 cup sour cream in dips")]),
]


ALIASES = {
    "all-purpose flour": ["flour", "plain flour", "ap flour", "all purpose flour"],
    "egg": ["eggs", "large egg", "large eggs"],
    "unsalted butter": ["butter", "softened butter", "room temperature butter"],
    "milk": ["whole milk", "2% milk", "low-fat milk"],
    "tomato": ["tomatoes", "fresh tomato", "fresh tomatoes"],
    "bell pepper": ["capsicum", "sweet pepper", "bell peppers"],
    "red onion": ["onion", "red onions"],
    "plain yogurt": ["yogurt", "greek yogurt", "plain greek yogurt"],
    "vegetable oil": ["oil", "neutral oil", "canola oil"],
    "unsweetened cocoa powder": ["cocoa powder", "baking cocoa", "unsweetened cocoa"],
    "vanilla extract": ["vanilla", "pure vanilla extract"],
    "chickpeas": ["chana", "garbanzo beans", "garbanzo", "canned chickpeas"],
    "cooked rice": ["leftover rice", "rice"],
    "cooked pasta": ["leftover pasta", "pasta"],
    "white fish": ["fish fillet", "cod", "tilapia"],
    "ground meat": ["ground beef", "ground lamb", "ground chicken"],
}


RECIPE_ID_OVERRIDES = {
    "Basic Vanilla Cake": "vanilla_cake_basic",
    "Basic Chocolate Cake": "chocolate_cake_basic",
}


SUBSTITUTION_ID_OVERRIDES = {
    "unsalted butter": "sub_butter_baking",
}


def build_recipe(record: tuple[str, str, str, str, list[str], int]) -> dict:
    cuisine, cooking_type, title, description, names, minutes = record
    recipe_id = RECIPE_ID_OVERRIDES.get(title, slugify(title))
    ingredients = []
    for index, name in enumerate(names, start=1):
        if name in {"salt", "black pepper", "cinnamon", "cardamom", "cumin", "oregano", "paprika", "turmeric", "garam masala", "chili powder"}:
            raw = f"1 teaspoon {name}"
            quantity = 1
            unit = "teaspoon"
        elif name in {"lemon juice", "lime juice", "olive oil", "vegetable oil", "vinegar", "honey", "balsamic vinegar"}:
            raw = f"2 tablespoons {name}"
            quantity = 2
            unit = "tablespoon"
        elif name in {"egg"}:
            raw = "2 large eggs"
            quantity = 2
            unit = "large"
        elif name in {"all-purpose flour", "sugar", "rice", "basmati rice", "pasta", "milk", "vegetable broth", "chicken broth"}:
            raw = f"1 cup {name}"
            quantity = 1
            unit = "cup"
        elif index <= 2:
            raw = f"2 cups {name}"
            quantity = 2
            unit = "cup"
        else:
            raw = f"1 cup {name}"
            quantity = 1
            unit = "cup"
        ingredients.append(ingredient(raw, name, quantity, unit))

    if cooking_type == "no cooking":
        instructions = [
            "Prepare and measure all ingredients.",
            "Combine the main ingredients in a large bowl.",
            "Add seasonings, herbs, and dressing ingredients.",
            "Toss or mix until evenly combined.",
            "Taste, adjust seasoning, and serve chilled or at room temperature.",
        ]
    elif cooking_type == "baking":
        instructions = [
            "Preheat the oven and prepare the baking pan.",
            "Combine dry ingredients in one bowl.",
            "Combine wet ingredients in a separate bowl.",
            "Mix wet and dry ingredients until just combined.",
            "Bake until set and lightly browned.",
            "Cool slightly before serving.",
        ]
    elif cooking_type == "grill":
        instructions = [
            "Preheat the grill to medium-high heat.",
            "Season or marinate the main ingredients.",
            "Place ingredients on the grill in an even layer.",
            "Cook, turning as needed, until browned and cooked through.",
            "Rest briefly, garnish, and serve.",
        ]
    else:
        instructions = [
            "Prepare and chop all ingredients.",
            "Heat oil or fat in a pan over medium heat.",
            "Cook aromatics until softened.",
            "Add the remaining ingredients and seasonings.",
            "Simmer or cook until tender and flavorful.",
            "Taste, adjust seasoning, and serve warm.",
        ]

    tags = sorted({cuisine.lower(), cooking_type, "vegetarian" if "chicken" not in names and "ground beef" not in names and "steak" not in names and "shrimp" not in names and "ground lamb" not in names and "salmon" not in names and "white fish" not in names else "protein", "quick" if minutes <= 30 else "family"})
    return {
        "id": recipe_id,
        "title": title,
        "description": description,
        "ingredients": ingredients,
        "instructions": instructions,
        "tags": tags,
        "cuisine": cuisine.lower(),
        "cooking_type": cooking_type,
        "meal_type": "dessert" if any(word in title.lower() for word in ["cake", "cookies", "biscotti", "crisp", "muffins", "bread", "churro"]) else "main",
        "difficulty": "easy" if minutes <= 40 else "medium",
        "total_time_minutes": minutes,
    }


def build_substitution(record: tuple[str, str, list[tuple[str, str]]]) -> dict:
    ingredient_name, context, options = record
    substitution_id = SUBSTITUTION_ID_OVERRIDES.get(
        ingredient_name,
        f"sub_{slugify(ingredient_name)}_{slugify(context)}",
    )
    return {
        "id": substitution_id,
        "ingredient": ingredient_name,
        "context": context,
        "substitutes": [
            {
                "name": name,
                "ratio": ratio,
                "household_likelihood": "high" if index == 0 else "medium" if index == 1 else "low",
                "best_for": [context, "everyday recipes", "pantry cooking"],
                "avoid_for": ["delicate recipes where the original ingredient is essential"],
                "notes": f"Use {name} when {ingredient_name} is unavailable; adjust taste and texture as needed.",
            }
            for index, (name, ratio) in enumerate(options)
        ],
    }


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n", encoding="utf-8")


def main() -> None:
    recipe_ids = set()
    for record in RECIPES:
        recipe = build_recipe(record)
        if recipe["id"] in recipe_ids:
            raise ValueError(f"Duplicate recipe id: {recipe['id']}")
        recipe_ids.add(recipe["id"])
        write_json(RECIPES_DIR / f"{recipe['id']}.json", recipe)

    substitution_ids = set()
    for record in SUBSTITUTIONS:
        substitution = build_substitution(record)
        if substitution["id"] in substitution_ids:
            raise ValueError(f"Duplicate substitution id: {substitution['id']}")
        substitution_ids.add(substitution["id"])
        write_json(SUBSTITUTIONS_DIR / f"{substitution['id'].replace('sub_', '')}.json", substitution)

    ingredient_names = set()
    for recipe in map(build_recipe, RECIPES):
        for item in recipe["ingredients"]:
            ingredient_names.add(item["name"])
    for name, _, options in SUBSTITUTIONS:
        ingredient_names.add(name)
        for substitute_name, _ in options:
            ingredient_names.add(substitute_name)

    canonical = {
        "ingredients": [
            {
                "name": name,
                "aliases": sorted(set(ALIASES.get(name, []))),
            }
            for name in sorted(ingredient_names)
        ]
    }
    write_json(INGREDIENTS_PATH, canonical)

    cuisine_counts = Counter(record[0].lower() for record in RECIPES)
    type_counts = Counter(record[1] for record in RECIPES)
    print(f"recipes: {len(RECIPES)}")
    print(f"substitutions: {len(SUBSTITUTIONS)}")
    print(f"canonical ingredients: {len(canonical['ingredients'])}")
    print(f"cuisines: {dict(sorted(cuisine_counts.items()))}")
    print(f"cooking types: {dict(sorted(type_counts.items()))}")


if __name__ == "__main__":
    main()
