from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date


class ProjectPlaceResponse(BaseModel):
    id: int
    project_id: int
    external_id: int
    title: str
    notes: Optional[str]
    is_visited: bool

    class Config:
        from_attributes = True


class ProjectPlaceCreate(BaseModel):
    external_id: int


class ProjectPlaceUpdate(BaseModel):
    notes: Optional[str] = None
    is_visited: Optional[bool] = None


class PlaceInput(BaseModel):
    external_id: int


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    start_date: Optional[date]
    is_completed: bool
    places: List[ProjectPlaceResponse] = []

    class Config:
        from_attributes = True


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    start_date: Optional[date] = None
    places: Optional[List[PlaceInput]] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    start_date: Optional[date] = None
