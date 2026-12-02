from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ingestion.supplier_file import process_supplier_file
from app.models.entities import Ingredient, Supplier, SupplierPrice
from app.services.costing import convert_to_base


def import_supplier_file(
    file_path: str,
    session: Session,
) -> dict:
    """Validate and load supplier prices into the database.

    The caller controls the database transaction and commit.
    """

    report = process_supplier_file(file_path)

    inserted = 0
    updated = 0
    unchanged = 0
    rejected = list(report["rejected"])

    seen_records = set()

    for row in report["accepted"]:

        supplier = session.scalar(
            select(Supplier).where(
                func.lower(Supplier.name)
                == row["supplier"].lower()
            )
        )

        ingredient = session.scalar(
            select(Ingredient).where(
                func.lower(Ingredient.name)
                == row["ingredient"].lower()
            )
        )

        errors = []

        if supplier is None:
            errors.append("Supplier does not exist.")

        if ingredient is None:
            errors.append("Ingredient does not exist.")

        if errors:
            rejected.append({
                "row_number": row["row_number"],
                "supplier": row["supplier"],
                "ingredient": row["ingredient"],
                "errors": errors,
            })
            continue

        quantity = Decimal(row["pack_quantity"])
        price = Decimal(row["price"])
        effective_date = date.fromisoformat(
            row["effective_date"]
        )

        try:
            convert_to_base(
                quantity,
                row["pack_unit"],
                ingredient.base_unit,
            )
        except ValueError as exc:
            rejected.append({
                "row_number": row["row_number"],
                "supplier": row["supplier"],
                "ingredient": row["ingredient"],
                "errors": [str(exc)],
            })
            continue

        record_key = (
            supplier.id,
            ingredient.id,
            effective_date,
            row["currency"],
        )

        if record_key in seen_records:
            rejected.append({
                "row_number": row["row_number"],
                "supplier": row["supplier"],
                "ingredient": row["ingredient"],
                "errors": ["Duplicate record in uploaded file."],
            })
            continue

        seen_records.add(record_key)

        existing = session.scalar(
            select(SupplierPrice).where(
                SupplierPrice.supplier_id == supplier.id,
                SupplierPrice.ingredient_id == ingredient.id,
                SupplierPrice.effective_date == effective_date,
                SupplierPrice.currency == row["currency"],
            )
        )

        values = {
            "pack_quantity": quantity,
            "pack_unit": row["pack_unit"],
            "price": price,
            "currency": row["currency"],
        }

        if existing is None:
            session.add(
                SupplierPrice(
                    supplier_id=supplier.id,
                    ingredient_id=ingredient.id,
                    effective_date=effective_date,
                    **values,
                )
            )
            inserted += 1

        else:
            changed = any(
                getattr(existing, key) != value
                for key, value in values.items()
            )

            if changed:
                for key, value in values.items():
                    setattr(existing, key, value)

                updated += 1
            else:
                unchanged += 1

    session.flush()

    rejected.sort(key=lambda item: item["row_number"])

    return {
        "filename": report["filename"],
        "total_rows": report["total_rows"],
        "validated_rows": report["accepted_count"],
        "inserted": inserted,
        "updated": updated,
        "unchanged": unchanged,
        "rejected_count": len(rejected),
        "rejected": rejected,
    }