from pydantic import BaseModel, Field
from typing import Optional


class ReviewCreate(BaseModel):
    user_id: str
    product_id: str
    rating: int = Field(ge=1, le=5)
    title: str
    comment: str


class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    title: Optional[str] = None
    comment: Optional[str] = None
