import asyncio
from fastapi import Body, FastAPI, Depends, HTTPException, status
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from shared.config import settings
from app.logger import configure_json_logger
from app.database import engine
from app.models import Base
from app.auth import create_access_token, get_current_user
from app.security import verify_password
from sqlalchemy import select
from sqlalchemy import text
from app.schemas import TokenResponse, TokenRequest
from app.routers.health import router as health_router
from app.routers.cameras import router as cameras_router
from app.routers.events import router as events_router
from app.routers.analytics import router as analytics_router
from app.routers.alerts import router as alerts_router
from app.routers.metrics import router as metrics_router
from app.routers.funnel import router as funnel_router
from app.routers.sales import router as sales_router
from app.routers.zones import router as zones_router
from app.routers.anomalies import router as anomalies_router
from app.websocket import websocket_router
from app.routers.users import router as users_router
from app.security import hash_password, gen_user_id
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import AsyncSessionLocal
from app.models import User

logger = configure_json_logger('api_gateway')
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
app.include_router(metrics_router, prefix='/api/v1')
app.include_router(funnel_router, prefix='/api/v1')
app.include_router(sales_router, prefix='/api/v1')
app.include_router(zones_router, prefix='/api/v1')
app.include_router(anomalies_router, prefix='/api/v1')
app.include_router(websocket_router, prefix='/api/v1')
app.include_router(users_router, prefix='/api/v1')


@app.get('/')
async def root():
    return {
        'service': 'Purplle Store Intelligence API',
        'status': 'ok',
        'metrics_endpoint': '/api/v1/metrics',
        'funnel_endpoint': '/api/v1/funnel',
        'docs': '/docs',
    }


@app.on_event('startup')
async def startup():
    logger.info('Starting API gateway')
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Seed initial admin user if no users exist
    async with AsyncSessionLocal() as session:  # type: AsyncSession
        result = await session.execute(text("SELECT count(1) FROM users"))
        count = result.scalar_one()
        if count == 0:
            admin_username = settings.admin_user
            admin_pw = settings.admin_password
            admin_id = gen_user_id(admin_username)
            hashed = hash_password(admin_pw)
            admin = User(id=admin_id, username=admin_username, hashed_password=hashed, is_active=True, is_superuser=True)
            session.add(admin)
            await session.commit()
            logger.info(f'Created initial admin user: {admin_username}')


@app.post('/api/v1/token', response_model=TokenResponse)
@limiter.limit('10/minute')
async def token(request: Request, credentials: TokenRequest = Body(...)):
    # Authenticate against users table
    async with AsyncSessionLocal() as session:  # type: AsyncSession
        q = await session.execute(select(User).where(User.username == credentials.username))
        user = q.scalar_one_or_none()
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid credentials')
        if not verify_password(credentials.password, user.hashed_password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid credentials')
        access_token = create_access_token(subject=credentials.username)
        return TokenResponse(access_token=access_token)


@app.get('/healthz')
async def readiness():
    return {'status': 'healthy'}


@app.middleware('http')
async def add_process_time_header(request, call_next):
    response = await call_next(request)
    response.headers['x-powered-by'] = 'Purplle Store Intelligence'
    return response
