from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .db import get_db
from .models import User
from .schemas import UserCreate, UserResponse
from .auth import get_current_user
from .security import hash_password, gen_user_id

router = APIRouter(tags=['users'])


@router.post('/users', response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate, current_user: str = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == user.username))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Username already exists')
    hashed = hash_password(user.password)
    user_obj = User(id=gen_user_id(user.username), username=user.username, hashed_password=hashed, full_name=user.full_name, email=user.email, is_active=True)
    db.add(user_obj)
    await db.commit()
    await db.refresh(user_obj)
    return user_obj


@router.get('/users/me', response_model=UserResponse)
async def get_current_user_profile(current_user: str = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == current_user))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')
    return user
