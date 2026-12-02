from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.services.costing import calculate_recipe_cost


router = APIRouter(
    prefix="/api/recipes",
    tags=["Recipe Costing"],
)


@router.get("/{recipe_id}/cost")
def get_recipe_cost(
    recipe_id: int,
    db: Session = Depends(get_db),
):
    """Return a detailed cost and profitability report."""

    try:
        return calculate_recipe_cost(db, recipe_id)

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc