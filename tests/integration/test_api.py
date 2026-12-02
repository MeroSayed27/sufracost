
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.core.dependencies import get_db
from app.main import app
from app.models.entities import (
    Ingredient,
    Recipe,
    RecipeIngredient,
    Supplier,
    SupplierPrice,
)


@pytest.fixture
def api():
    """Create an isolated database for each API test."""

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            yield client, TestSession
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_health_endpoint(api):
    client, _ = api

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_recipe_cost_endpoint(api):
    client, session_factory = api

    with session_factory() as db:
        supplier = Supplier(name="Test Supplier")
        ingredient = Ingredient(
            name="Chicken breast",
            base_unit="g",
        )
        recipe = Recipe(
            name="Test Chicken Bowl",
            servings=2,
            selling_price=Decimal("100.00"),
            currency="EGP",
        )

        db.add_all([supplier, ingredient, recipe])
        db.flush()

        db.add(
            RecipeIngredient(
                recipe_id=recipe.id,
                ingredient_id=ingredient.id,
                quantity=Decimal("200"),
                unit="g",
            )
        )

        db.add(
            SupplierPrice(
                supplier_id=supplier.id,
                ingredient_id=ingredient.id,
                pack_quantity=Decimal("1"),
                pack_unit="kg",
                price=Decimal("100.00"),
                currency="EGP",
                effective_date=date.today(),
            )
        )

        db.commit()
        recipe_id = recipe.id

    response = client.get(
        f"/api/recipes/{recipe_id}/cost"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_recipe_cost"] == 20.00
    assert result["cost_per_serving"] == 10.00
    assert result["gross_profit_per_serving"] == 90.00
    assert result["food_cost_percentage"] == 10.00


def test_supplier_csv_upload(api):
    client, session_factory = api

    with session_factory() as db:
        db.add(Supplier(name="Test Supplier"))
        db.add(
            Ingredient(
                name="Tomato",
                base_unit="g",
            )
        )
        db.commit()

    csv_content = (
        "supplier,ingredient,pack_quantity,pack_unit,"
        "price,currency,effective_date\n"
        f"Test Supplier,Tomato,1,kg,40.00,EGP,{date.today()}\n"
        f"Test Supplier,Tomato,1,kg,-5,EGP,{date.today()}\n"
    )

    response = client.post(
        "/api/imports/supplier-prices",
        files={
            "file": (
                "test_prices.csv",
                csv_content.encode("utf-8"),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_rows"] == 2
    assert result["validated_rows"] == 1
    assert result["inserted"] == 1
    assert result["rejected_count"] == 1
