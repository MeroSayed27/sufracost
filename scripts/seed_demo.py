from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.core.database import Base, SessionLocal, engine
from app.models.entities import (
    Ingredient,
    Recipe,
    RecipeIngredient,
    Supplier,
    SupplierPrice,
)

# These are fictional demonstration records.
# Prices are illustrative, not current market quotations.

SUPPLIERS = [
    "Demo Supplier A",
    "Demo Supplier B",
]

INGREDIENTS = [
    {
        "name": "Chicken breast",
        "name_ar": "صدور دجاج",
        "base_unit": "g",
        "category": "Meat",
    },
    {
        "name": "Tomato",
        "name_ar": "طماطم",
        "base_unit": "g",
        "category": "Vegetables",
    },
    {
        "name": "Rice",
        "name_ar": "أرز",
        "base_unit": "g",
        "category": "Grains",
    },
    {
        "name": "Olive oil",
        "name_ar": "زيت زيتون",
        "base_unit": "ml",
        "category": "Oils",
    },
]


def get_or_create_supplier(session, name):
    supplier = session.scalar(
        select(Supplier).where(Supplier.name == name)
    )

    if supplier is None:
        supplier = Supplier(name=name)
        session.add(supplier)
        session.flush()

    return supplier


def get_or_create_ingredient(session, details):
    ingredient = session.scalar(
        select(Ingredient).where(
            Ingredient.name == details["name"]
        )
    )

    if ingredient is None:
        ingredient = Ingredient(**details)
        session.add(ingredient)
        session.flush()

    return ingredient


def save_supplier_price(
    session,
    supplier,
    ingredient,
    pack_quantity,
    pack_unit,
    price,
):
    today = date.today()

    record = session.scalar(
        select(SupplierPrice).where(
            SupplierPrice.supplier_id == supplier.id,
            SupplierPrice.ingredient_id == ingredient.id,
            SupplierPrice.effective_date == today,
        )
    )

    if record is None:
        record = SupplierPrice(
            supplier_id=supplier.id,
            ingredient_id=ingredient.id,
            effective_date=today,
            pack_quantity=Decimal(str(pack_quantity)),
            pack_unit=pack_unit,
            price=Decimal(str(price)),
            currency="EGP",
        )
        session.add(record)
    else:
        record.pack_quantity = Decimal(str(pack_quantity))
        record.pack_unit = pack_unit
        record.price = Decimal(str(price))


def create_recipe(session, ingredients):
    recipe = session.scalar(
        select(Recipe).where(
            Recipe.name == "Chicken & Rice Bowl"
        )
    )

    if recipe is None:
        recipe = Recipe(
            name="Chicken & Rice Bowl",
            description="Chicken, rice, tomato and olive oil.",
            instructions="Cook the rice, prepare the chicken, and combine.",
            cooking_time_minutes=30,
            servings=2,
            selling_price=Decimal("120.00"),
            currency="EGP",
        )
        session.add(recipe)
        session.flush()

    quantities = {
        "Chicken breast": Decimal("300"),
        "Rice": Decimal("150"),
        "Tomato": Decimal("100"),
        "Olive oil": Decimal("10"),
    }

    for name, ingredient in ingredients.items():
        line = session.scalar(
            select(RecipeIngredient).where(
                RecipeIngredient.recipe_id == recipe.id,
                RecipeIngredient.ingredient_id == ingredient.id,
            )
        )

        if line is None:
            line = RecipeIngredient(
                recipe_id=recipe.id,
                ingredient_id=ingredient.id,
                quantity=quantities[name],
                unit=ingredient.base_unit,
            )
            session.add(line)
        else:
            line.quantity = quantities[name]
            line.unit = ingredient.base_unit


def seed_database():
    Base.metadata.create_all(bind=engine)

    with SessionLocal.begin() as session:
        supplier_a = get_or_create_supplier(
            session, SUPPLIERS[0]
        )
        supplier_b = get_or_create_supplier(
            session, SUPPLIERS[1]
        )

        ingredients = {
            item["name"]: get_or_create_ingredient(
                session, item
            )
            for item in INGREDIENTS
        }

        prices_a = {
            "Chicken breast": "185.00",
            "Tomato": "28.00",
            "Rice": "42.00",
            "Olive oil": "250.00",
        }

        prices_b = {
            "Chicken breast": "179.00",
            "Tomato": "31.50",
        }

        for name, price in prices_a.items():
            unit = ingredients[name].base_unit
            save_supplier_price(
                session,
                supplier_a,
                ingredients[name],
                1000,
                unit,
                price,
            )

        for name, price in prices_b.items():
            unit = ingredients[name].base_unit
            save_supplier_price(
                session,
                supplier_b,
                ingredients[name],
                1000,
                unit,
                price,
            )

        create_recipe(session, ingredients)

    print("Demo data saved successfully.")
    print("Suppliers:", len(SUPPLIERS))
    print("Ingredients:", len(INGREDIENTS))
    print("Recipe: Chicken & Rice Bowl")
    print("Prices: Fictional sample data in EGP")


if __name__ == "__main__":
    seed_database()