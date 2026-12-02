from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.ingestion.import_service import import_supplier_file


router = APIRouter(
    prefix="/api/imports",
    tags=["Supplier Imports"],
)

MAX_UPLOAD_SIZE = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}


@router.post("/supplier-prices")
def upload_supplier_prices(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload and import a supplier CSV or Excel price list."""

    filename = file.filename or ""
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported.",
        )

    temporary_path = None

    try:
        total_size = 0

        with NamedTemporaryFile(
            mode="wb",
            suffix=extension,
            delete=False,
        ) as temporary_file:

            temporary_path = Path(temporary_file.name)

            while True:
                chunk = file.file.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_UPLOAD_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Maximum upload size is 5 MB.",
                    )

                temporary_file.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty.",
            )

        report = import_supplier_file(
            str(temporary_path),
            db,
        )

        db.commit()

        # Return the original uploaded filename,
        # not the temporary filesystem filename.
        report["filename"] = Path(filename).name

        return report

    except HTTPException:
        db.rollback()
        raise

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database import failed. Changes were rolled back.",
        ) from exc

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

        file.file.close()