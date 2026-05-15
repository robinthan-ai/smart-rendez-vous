from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_env: str = 'development'
    public_base_url: str = 'http://localhost:8000'
    cors_origins: str = 'http://localhost:5173,http://localhost:3000'
    database_url: str = 'postgresql+psycopg://postgres:postgres@localhost:5432/marchetamil_ai'

    openai_api_key: str = Field(default='')
    openai_model: str = 'gpt-4.1-mini'
    openai_image_model: str = 'gpt-image-1'

    storage_provider: str = 'local'
    local_storage_dir: Path = Path('./data/media')

    whatsapp_verify_token: str = ''
    whatsapp_webhook_secret: str = ''
    whatsapp_input_only: bool = True

    viber_auth_token: str = ''
    viber_webhook_secret: str = ''
    viber_input_only: bool = True

    marchetamil_api_base_url: str = 'https://www.MarcheTamil.fr/api'
    marchetamil_api_key: str = ''
    marchetamil_dry_run: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(',') if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
