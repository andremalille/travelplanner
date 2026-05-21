from fastapi import APIRouter, Depends, HTTPException, status
import httpx
from typing import List
from sqlalchemy.orm import Session
from database import get_db
import models, schemas


router = APIRouter(prefix='/projects', tags=['projects'])
MAX_PLACES_PER_PRODUCT = 10
ARTIC_URL = 'https://api.artic.edu/api/v1/artworks'


async def fetch_artwork(external_id: int) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(f"{ARTIC_URL}/{external_id}", params={"fields": "id,title"})
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json().get("data")


@router.get('/', response_model=List[schemas.ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    return db.query(models.Project).all()


@router.get('/{project_id}', response_model=List[schemas.ProjectResponse])
def list_projects(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return project


@router.post('/', response_model=schemas.ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(payload: schemas.ProjectCreate, db: Session = Depends(get_db)):
    places_input = payload.places or []
    if len(places_input) > MAX_PLACES_PER_PRODUCT:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    
    validated = []
    seen = set()
    for place in places_input:
        if place.external_id in seen:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        seen.add(place)
        artwork = await fetch_artwork(place.external_id)
        if not artwork:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        validated.append({"external_id": place.external_id, "title": artwork["title"]})
    
    project = models.Project(
        name=payload.name, 
        description=payload.description, 
        start_date=payload.start_date
        )
    db.add(project)
    db.flush()
 
    for item in validated:
        db.add(models.ProjectPlace(project_id=project.id, **item))
 
    db.commit()
    db.refresh(project)
    return project


@router.patch("/{project_id}", response_model=schemas.ProjectResponse)
def update_project(project_id: int, payload: schemas.ProjectUpdate, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project
 
 
@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    if any(p.is_visited for p in project.places):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a project that has visited places",
        )
    db.delete(project)
    db.commit()
