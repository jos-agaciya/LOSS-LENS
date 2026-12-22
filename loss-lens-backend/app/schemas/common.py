from typing import Any, Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class Meta(BaseModel):
    duplicate:bool|None=None
    run_id: str | None = None
    dataset_mode: str | None = None
    integration_mode: str | None = None
    is_mock: bool = False
    schema_version: str = "1.0"
    page: int | None = None
    page_size: int | None = None
    total: int | None = None
    total_pages: int | None = None


class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T
    meta: Meta = Meta()
