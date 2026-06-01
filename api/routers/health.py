from fastapi import APIRouter
from shared.config import settings

router = APIRouter()


@router.get('/health', summary='Service health check')
async def health() -> dict:
    return {
        'status': 'ok',
        'service': 'api',
        'supabase_url': str(settings.supabase_url) if settings.supabase_url else None,
        'database_url': settings.database_url,
        'redis_url': settings.redis_connection,
    }
