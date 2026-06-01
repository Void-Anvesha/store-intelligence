from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import User
from app.security import hash_password, gen_user_id
from app.auth import get_current_user
from app.schemas import CameraResponse
from typing import List

router = APIRouter(tags=['users'])


@router.post('/users', status_code=201)
async def create_user(username: str, password: str, full_name: str | None = None, email: str | None = None, db: AsyncSession = Depends(get_db), current_user: str = Depends(get_current_user)):
    # current_user is username string; authorization checks omitted for brevity
    q = await db.execute(select(User).where(User.username == username))
    existing = q.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User exists')
    user = User(
        id=gen_user_id(username),
        username=username,
        hashed_password=hash_password(password),
        full_name=full_name,
        email=email,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    return {'username': username, 'created': True}


@router.get('/users', response_model=List[dict])
async def list_users(db: AsyncSession = Depends(get_db), current_user: str = Depends(get_current_user)):
    result = await db.execute(select(User))
    users = result.scalars().all()
    return [{'username': u.username, 'email': u.email, 'is_active': u.is_active} for u in users]
