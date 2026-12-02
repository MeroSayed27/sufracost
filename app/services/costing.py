from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.entities import (
    Ingredient,
    Recipe,
    RecipeIngredient,
    SupplierPrice,
)


UNIT_FACTORS = {
    "mg": ("mass", Decimal("0.001")),
    "g": ("mass", Decimal("1")),
    "kg": ("mass", Decimal("1000")),
    "ml": ("volume", Decimal("1")),
    "l": ("volume", Decimal("1000")),
    "each": ("count", Decimal("1")),
    "piece": ("count", Decimal("1")),
    "pcs": ("count", Decimal("1")),
}

BASE_UNITS = {
    "g": "mass",
    "ml": "volume",
    "each": "count",
}

MONEY = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)


def convert_to_base(
    quantity: Decimal,
    unit: str,
    base_unit: str,
) -> Decimal:
    """Convert a supported quantity into an ingredient's base unit."""

    unit = unit.strip().lower()
    base_unit = base_unit.strip().lower()

    if base_unit not in BASE_UNITS:
        raise ValueError(f"Unsupported base unit: {base_unit}")

    if unit not in UNIT_FACTORS:
        raise ValueError(f"Unsupported measurement unit: {unit}")

    unit_type, factor = UNIT_FACTORS[unit]

    if unit_type != BASE_UNITS[base_unit]:
        raise ValueError(
            f"Cannot convert {unit} into {base_unit}"
        )

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero")

    return quantity * factor


def find_best_supplier(
    session: Session,
    ingredient: Ingredient,
    currency: str,
) -> dict:
    """Compare the latest available price from each supplier."""

    statement = (
        select(SupplierPrice)
        .where(
            SupplierPrice.ingredient_id == ingredient.id,
            SupplierPrice.effective_date <= date.today(),
        )
        .options(joinedload(SupplierPrice.supplier))
        .order_by(
            SupplierPrice.supplier_id,
            SupplierPrice.effective_date.desc(),
            SupplierPrice.id.desc(),
        )
    )

    records = session.scalars(statement).all()

    latest_by_supplier = {}

    for record in records:
        if record.supplier_id not in latest_by_supplier:
            latest_by_supplier[record.supplier_id] = record

    candidates = []

    for record in latest_by_supplier.values():

        if record.currency != currency:
            continue

        pack_quantity = convert_to_base(
            Decimal(record.pack_quantity),
            record.pack_unit,
            ingredient.base_unit,
        )

        unit_price = Decimal(record.price) / pack_quantity

        candidates.append({
            "supplier": record.supplier.name,
            "unit_price": unit_price,
            "currency": record.currency,
        })

    if not candidates:
        raise ValueError(
            f"No valid {currency} supplier price found "
            f"for {ingredient.name}"
        )

    return min(candidates, key=lambda item: item["unit_price"])


def calculate_recipe_cost(
    session: Session,
    recipe_id: int,
) -> dict:
    """Calculate recipe cost using the latest competitive supplier prices."""

    statement = (
        select(Recipe)
        .where(Recipe.id == recipe_id)
        .options(
            selectinload(Recipe.ingredients)
            .selectinload(RecipeIngredient.ingredient)
        )
    )

    recipe = session.scalar(statement)

    if recipe is None:
        raise LookupError(f"Recipe {recipe_id} was not found")

    if not recipe.ingredients:
        raise ValueError("The recipe has no ingredients")

    lines = []
    total_cost = Decimal("0")

    for line in recipe.ingredients:

        ingredient = line.ingredient

        supplier = find_best_supplier(
            session,
            ingredient,
            recipe.currency,
        )

        quantity = convert_to_base(
            Decimal(line.quantity),
            line.unit,
            ingredient.base_unit,
        )

        line_cost = money(
            quantity * supplier["unit_price"]
        )

        total_cost += line_cost

        lines.append({
            "ingredient": ingredient.name,
            "ingredient_ar": ingredient.name_ar,
            "quantity": str(line.quantity),
            "unit": line.unit,
            "supplier": supplier["supplier"],
            "line_cost": line_cost,
        })

    total_cost = money(total_cost)

    cost_per_serving = money(
        total_cost / Decimal(recipe.servings)
    )

    selling_price = Decimal(recipe.selling_price)

    gross_profit = money(
        selling_price - cost_per_serving
    )

    food_cost_percentage = None

    if selling_price > 0:
        food_cost_percentage = (
            cost_per_serving / selling_price * Decimal("100")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return {
        "recipe_id": recipe.id,
        "recipe_name": recipe.name,
        "currency": recipe.currency,
        "servings": recipe.servings,
        "ingredients": lines,
        "total_recipe_cost": total_cost,
        "cost_per_serving": cost_per_serving,
        "selling_price_per_serving": money(selling_price),
        "gross_profit_per_serving": gross_profit,
        "food_cost_percentage": food_cost_percentage,
    }