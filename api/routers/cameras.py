from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .db import get_db
from .models import Camera
from .schemas import CameraCreate, CameraResponse
from .auth import get_current_user

router = APIRouter(tags=['cameras'])


@router.post('/cameras', response_model=CameraResponse, status_code=status.HTTP_201_CREATED)
async def create_camera(camera: CameraCreate, current_user: str = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    new_camera = Camera(**camera.dict())
    db.add(new_camera)
    await db.commit()
    await db.refresh(new_camera)
    return new_camera


@router.get('/cameras', response_model=List[CameraResponse])
async def list_cameras(limit: int = 50, offset: int = 0, current_user: str = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Camera).limit(limit).offset(offset))
    return result.scalars().all()
