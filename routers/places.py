from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List
import httpx
import models
import schemas
from database import get_db

router = APIRouter(prefix="/projects/{project_id}/places", tags=["places"])

MAX_PLACES = 10
ARTIC_URL = "https://api.artic.edu/api/v1/artworks"


async def fetch_artwork(external_id: int) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(f"{ARTIC_URL}/{external_id}", params={"fields": "id,title"})
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json().get("data")


def get_project_or_404(project_id: int, db: Session) -> models.Project:
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return project


def sync_completion(project: models.Project, db: Session):
    project.is_completed = bool(project.places) and all(p.is_visited for p in project.places)
    db.commit()


@router.get("/", response_model=List[schemas.ProjectPlaceResponse])
def list_places(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(project_id, db)
    return db.query(models.ProjectPlace).filter(models.ProjectPlace.project_id == project_id).all()


@router.get("/{place_id}", response_model=schemas.ProjectPlaceResponse)
def get_place(project_id: int, place_id: int, db: Session = Depends(get_db)):
    get_project_or_404(project_id, db)
    place = db.query(models.ProjectPlace).filter(
        and_(models.ProjectPlace.id == place_id, models.ProjectPlace.project_id == project_id)
    ).first()
    if not place:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return place


@router.post("/", response_model=schemas.ProjectPlaceResponse, status_code=status.HTTP_201_CREATED)
async def add_place(project_id: int, payload: schemas.ProjectPlaceCreate, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)

    count = db.query(models.ProjectPlace).filter(models.ProjectPlace.project_id == project_id).count()
    if count >= MAX_PLACES:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)

    duplicate = db.query(models.ProjectPlace).filter(
        and_(models.ProjectPlace.project_id == project_id, models.ProjectPlace.external_id == payload.external_id)
    ).first()
    if duplicate:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This place is already in the project")

    artwork = await fetch_artwork(payload.external_id)
    if not artwork:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)

    place = models.ProjectPlace(project_id=project_id, external_id=payload.external_id, title=artwork["title"])
    db.add(place)
    db.commit()
    db.refresh(place)
    sync_completion(project, db)
    return place


@router.patch("/{place_id}", response_model=schemas.ProjectPlaceResponse)
def update_place(project_id: int, place_id: int, payload: schemas.ProjectPlaceUpdate, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)
    place = db.query(models.ProjectPlace).filter(
        and_(models.ProjectPlace.id == place_id, models.ProjectPlace.project_id == project_id)
    ).first()
    if not place:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(place, field, value)
    db.commit()
    db.refresh(place)
    sync_completion(project, db)
    return place