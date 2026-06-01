from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional
import json


def load_json_list(value: str):
    try:
        return json.loads(value)
    except Exception:
        return []


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore', protected_namespaces=('settings_',))

    supabase_url: Optional[AnyHttpUrl] = None
    supabase_key: Optional[str] = None
    supabase_db_url: Optional[str] = None
    supabase_db_user: Optional[str] = None
    supabase_db_password: Optional[str] = None
    supabase_db_name: Optional[str] = None
    supabase_db_host: Optional[str] = None
    supabase_db_port: Optional[int] = None

    redis_url: Optional[str] = None
    redis_host: Optional[str] = 'redis'
    redis_port: int = 6379
    kafka_bootstrap: str = 'redpanda:9092'

    # Admin credentials for development / bootstrap authentication
    admin_user: str = 'admin'
    admin_password: str = 'password'

    jwt_secret: str = 'changeme'
    jwt_algorithm: str = 'HS256'
    jwt_access_token_expire_minutes: int = 60

    video_sources: List[dict] = []
    detection_model_path: str = '/models/yolov8n.onnx'
    model_device: str = 'cpu'

    @property
    def database_url(self) -> str:
        if self.supabase_db_url:
            if self.supabase_db_url.startswith('postgresql://'):
                return self.supabase_db_url.replace('postgresql://', 'postgresql+asyncpg://', 1)
            return self.supabase_db_url
        if (
            self.supabase_db_user
            and self.supabase_db_password
            and self.supabase_db_host
            and self.supabase_db_port
            and self.supabase_db_name
        ):
            return (
                f"postgresql+asyncpg://{self.supabase_db_user}:{self.supabase_db_password}"
                f"@{self.supabase_db_host}:{self.supabase_db_port}/{self.supabase_db_name}"
            )
        raise ValueError('SUPABASE_DB_URL or full Supabase DB connection settings are required')

    @property
    def redis_connection(self) -> str:
        if self.redis_url:
            return self.redis_url
        return f"redis://{self.redis_host}:{self.redis_port}"

settings = Settings()
