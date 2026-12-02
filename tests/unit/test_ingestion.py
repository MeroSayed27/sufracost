from decimal import Decimal

import pandas as pd
import pytest

from app.ingestion.supplier_file import validate_supplier_rows
from app.services.costing import convert_to_base


def test_kilograms_to_grams():
    result = convert_to_base(
        Decimal("1"),
        "kg",
        "g",
    )

    assert result == Decimal("1000")


def test_litres_to_millilitres():
    result = convert_to_base(
        Decimal("1"),
        "l",
        "ml",
    )

    assert result == Decimal("1000")


def test_incompatible_units_are_rejected():
    with pytest.raises(ValueError):
        convert_to_base(
            Decimal("1"),
            "kg",
            "ml",
        )


def test_valid_supplier_record_is_accepted():
    frame = pd.DataFrame([{
        "supplier": "Demo Supplier A",
        "ingredient": "Chicken breast",
        "pack_quantity": "1",
        "pack_unit": "kg",
        "price": "185.00",
        "currency": "EGP",
        "effective_date": "2026-12-02",
    }])

    accepted, rejected = validate_supplier_rows(frame)

    assert len(accepted) == 1
    assert len(rejected) == 0
    assert accepted[0]["supplier"] == "Demo Supplier A"


def test_invalid_supplier_record_is_rejected():
    frame = pd.DataFrame([{
        "supplier": "Demo Supplier A",
        "ingredient": "Rice",
        "pack_quantity": "-1",
        "pack_unit": "box",
        "price": "-42",
        "currency": "EGP",
        "effective_date": "2026-99-99",
    }])

    accepted, rejected = validate_supplier_rows(frame)

    assert len(accepted) == 0
    assert len(rejected) == 1
    assert len(rejected[0]["errors"]) == 4