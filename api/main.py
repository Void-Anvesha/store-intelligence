import asyncio
from fastapi import FastAPI, Depends, HTTPException, status
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from shared.config import settings
from shared.logger import configure_json_logger
from .db import engine, AsyncSessionLocal, get_db
from .models import Base, User
from .auth import create_access_token, get_current_user
from .security import verify_password, hash_password, gen_user_id
from .routers.health import router as health_router
from .routers.cameras import router as cameras_router
from .routers.events import router as events_router
from .routers.analytics import router as analytics_router
from .routers.alerts import router as alerts_router
from .routers.users import router as users_router
from .schemas import TokenResponse, TokenRequest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = configure_json_logger('api')
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title='Purplle Store Intelligence API', version='1.0.0')
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*'],
)
app.include_router(health_router, prefix='/api/v1')
app.include_router(cameras_router, prefix='/api/v1')
app.include_router(events_router, prefix='/api/v1')
app.include_router(analytics_router, prefix='/api/v1')
app.include_router(alerts_router, prefix='/api/v1')
app.include_router(users_router, prefix='/api/v1')


@app.on_event('startup')
async def startup():
    logger.info('Starting API service')
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:  # type: AsyncSession
        result = await session.execute(select(User).where(User.username == settings.admin_user))
        user = result.scalar_one_or_none()
        if user is None:
            admin_id = gen_user_id(settings.admin_user)
            hashed = hash_password(settings.admin_password)
            admin = User(id=admin_id, username=settings.admin_user, hashed_password=hashed, is_active=True, is_superuser=True)
            session.add(admin)
            await session.commit()
            logger.info(f'Created initial admin user: {settings.admin_user}')


@app.post('/api/v1/token', response_model=TokenResponse)
@limiter.limit('10/minute')
async def token(request: TokenRequest):
    async with AsyncSessionLocal() as session:  # type: AsyncSession
        q = await session.execute(select(User).where(User.username == request.username))
        user = q.scalar_one_or_none()
        if user is None or not verify_password(request.password, user.hashed_password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid credentials')
        access_token = create_access_token(subject=request.username)
        return TokenResponse(access_token=access_token)


@app.get('/metrics')
async def metrics():
    data = generate_latest()
    return JSONResponse(content=data, media_type=CONTENT_TYPE_LATEST)


@app.middleware('http')
async def add_process_time_header(request: Request, call_next):
    response = await call_next(request)
    response.headers['x-powered-by'] = 'Purplle Store Intelligence'
    return response
