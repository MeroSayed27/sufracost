from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = {
    "supplier",
    "ingredient",
    "pack_quantity",
    "pack_unit",
    "price",
    "currency",
    "effective_date",
}

SUPPORTED_UNITS = {
    "mg", "g", "kg",
    "ml", "l",
    "each", "piece", "pcs",
}


def read_supplier_file(file_path: str | Path) -> pd.DataFrame:
    """Read a supplier CSV or Excel file."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    suffix = path.suffix.lower()

    if suffix == ".csv":
        frame = pd.read_csv(
            path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig",
        )

    elif suffix == ".xlsx":
        frame = pd.read_excel(
            path,
            dtype=str,
            keep_default_na=False,
            engine="openpyxl",
        )

    else:
        raise ValueError(
            "Only CSV and XLSX supplier files are supported."
        )

    frame.columns = [
        str(column).strip().lower().replace(" ", "_")
        for column in frame.columns
    ]

    missing = REQUIRED_COLUMNS - set(frame.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    return frame


def validate_supplier_rows(
    frame: pd.DataFrame,
) -> tuple[list[dict], list[dict]]:
    """Separate valid supplier records from rejected rows."""

    accepted = []
    rejected = []

    for row_number, (_, row) in enumerate(
        frame.iterrows(), start=2
    ):
        errors = []

        supplier = str(row["supplier"]).strip()
        ingredient = str(row["ingredient"]).strip()
        unit = str(row["pack_unit"]).strip().lower()
        currency = str(row["currency"]).strip().upper()

        if not supplier:
            errors.append("Supplier name is required.")

        if not ingredient:
            errors.append("Ingredient name is required.")

        if unit not in SUPPORTED_UNITS:
            errors.append(f"Unsupported unit: {unit}")

        if len(currency) != 3 or not currency.isalpha():
            errors.append("Currency must be a three-letter code.")

        try:
            quantity = Decimal(str(row["pack_quantity"]).strip())

            if not quantity.is_finite() or quantity <= 0:
                errors.append("Pack quantity must be positive.")
        except InvalidOperation:
            quantity = None
            errors.append("Invalid pack quantity.")

        try:
            price = Decimal(str(row["price"]).strip())

            if not price.is_finite() or price < 0:
                errors.append("Price cannot be negative.")
        except InvalidOperation:
            price = None
            errors.append("Invalid price.")

        try:
            effective_date = date.fromisoformat(
                str(row["effective_date"]).strip()
            )
        except ValueError:
            effective_date = None
            errors.append("Date must use YYYY-MM-DD format.")

        if errors:
            rejected.append({
                "row_number": row_number,
                "supplier": supplier,
                "ingredient": ingredient,
                "errors": errors,
            })
            continue

        accepted.append({
            "row_number": row_number,
            "supplier": supplier,
            "ingredient": ingredient,
            "pack_quantity": str(quantity),
            "pack_unit": unit,
            "price": str(price),
            "currency": currency,
            "effective_date": effective_date.isoformat(),
        })

    return accepted, rejected


def process_supplier_file(
    file_path: str | Path,
) -> dict:
    """Extract and validate a complete supplier file."""

    frame = read_supplier_file(file_path)
    accepted, rejected = validate_supplier_rows(frame)

    return {
        "filename": Path(file_path).name,
        "total_rows": len(frame),
        "accepted_count": len(accepted),
        "rejected_count": len(rejected),
        "accepted": accepted,
        "rejected": rejected,
    }