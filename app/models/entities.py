from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utc_now() -> datetime:
    """Return the current UTC time."""
    return datetime.now(timezone.utc)


class Supplier(Base):
    """A business that supplies ingredients."""

    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(
        String(120), unique=True, index=True
    )
    email: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    prices: Mapped[list["SupplierPrice"]] = relationship(
        back_populates="supplier"
    )


class Ingredient(Base):
    """An ingredient with a standard measurement unit."""

    __tablename__ = "ingredients"
    __table_args__ = (
        CheckConstraint(
            "base_unit IN ('g', 'ml', 'each')",
            name="ck_ingredient_base_unit",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(
        String(120), unique=True, index=True
    )
    name_ar: Mapped[str | None] = mapped_column(
        String(120), nullable=True
    )
    base_unit: Mapped[str] = mapped_column(String(12))
    category: Mapped[str | None] = mapped_column(
        String(80), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    supplier_prices: Mapped[list["SupplierPrice"]] = relationship(
        back_populates="ingredient"
    )
    recipe_lines: Mapped[list["RecipeIngredient"]] = relationship(
        back_populates="ingredient"
    )


class Recipe(Base):
    """A menu item made from one or more ingredients."""

    __tablename__ = "recipes"
    __table_args__ = (
        CheckConstraint("servings > 0", name="ck_recipe_servings"),
        CheckConstraint(
            "selling_price >= 0",
            name="ck_recipe_selling_price",
        ),
        CheckConstraint(
            "cooking_time_minutes IS NULL OR cooking_time_minutes > 0",
            name="ck_recipe_cooking_time",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), index=True)
    description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    instructions: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    cooking_time_minutes: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    servings: Mapped[int] = mapped_column(Integer, default=1)
    selling_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00")
    )
    currency: Mapped[str] = mapped_column(
        String(3), default="EGP"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    ingredients: Mapped[list["RecipeIngredient"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
    )


class RecipeIngredient(Base):
    """The quantity of one ingredient used in a recipe."""

    __tablename__ = "recipe_ingredients"
    __table_args__ = (
        CheckConstraint(
            "quantity > 0", name="ck_recipe_ingredient_quantity"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE")
    )
    ingredient_id: Mapped[int] = mapped_column(
        ForeignKey("ingredients.id", ondelete="RESTRICT")
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    unit: Mapped[str] = mapped_column(String(12))

    recipe: Mapped["Recipe"] = relationship(
        back_populates="ingredients"
    )
    ingredient: Mapped["Ingredient"] = relationship(
        back_populates="recipe_lines"
    )


class SupplierPrice(Base):
    """A dated purchase price for an ingredient from a supplier."""

    __tablename__ = "supplier_prices"
    __table_args__ = (
        CheckConstraint(
            "pack_quantity > 0", name="ck_supplier_pack_quantity"
        ),
        CheckConstraint(
            "price >= 0", name="ck_supplier_price"
        ),
        Index(
            "ix_supplier_price_history",
            "ingredient_id",
            "effective_date",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE")
    )
    ingredient_id: Mapped[int] = mapped_column(
        ForeignKey("ingredients.id", ondelete="CASCADE")
    )
    pack_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    pack_unit: Mapped[str] = mapped_column(String(12))
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(
        String(3), default="EGP"
    )
    effective_date: Mapped[date] = mapped_column(
        Date, default=date.today
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    supplier: Mapped["Supplier"] = relationship(
        back_populates="prices"
    )
    ingredient: Mapped["Ingredient"] = relationship(
        back_populates="supplier_prices"
    )