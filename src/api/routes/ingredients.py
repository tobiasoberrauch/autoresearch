from fastapi import APIRouter, Query
from uuid import UUID

router = APIRouter()


@router.get("/ingredients", response_model=dict)
async def list_ingredients(
    q: str | None = None,
    category: str | None = None,
    availability_status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    return {"items": [], "total": 0, "page": page, "page_size": page_size}
