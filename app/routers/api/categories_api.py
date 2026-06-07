from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryWithCount
from app.services.category_service import (
    get_categories_with_count,
    create_category,
    delete_category,
)


router = APIRouter(prefix="/api/categories", tags=["api categories"])


@router.get("", response_model=list[CategoryWithCount])
def api_get_categories(db: Session = Depends(get_db)):
    return get_categories_with_count(db)


@router.post("", response_model=CategoryResponse)
def api_create_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
):
    return create_category(db, data)


@router.delete("/{category_id}")
def api_delete_category(
    category_id: int,
    db: Session = Depends(get_db),
):
    deleted, error = delete_category(db, category_id)

    if not deleted:
        raise HTTPException(status_code=400, detail=error)

    return {
        "status": "success",
        "message": "Категория удалена",
    }