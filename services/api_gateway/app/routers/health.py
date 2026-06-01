from fastapi import APIRouter
from shared.config import settings

router = APIRouter()


@router.get('/health', summary='Service health check')
async def health() -> dict:
    return {
        'status': 'ok',
        'service': 'api_gateway',
        'supabase_url': str(settings.supabase_url) if settings.supabase_url else None,
        'database_url': settings.database_url,
        'kafka_bootstrap': settings.kafka_bootstrap,
    }
