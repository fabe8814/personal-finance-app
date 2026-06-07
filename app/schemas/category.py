from typing import Literal

from pydantic import BaseModel


class CategoryCreate(BaseModel):
    name: str
    type: Literal["income", "expense"]


class CategoryResponse(BaseModel):
    id: int
    name: str
    type: str

    model_config = {
        "from_attributes": True
    }


class CategoryWithCount(BaseModel):
    id: int
    name: str
    type: str
    transaction_count: int
    total_amount: float