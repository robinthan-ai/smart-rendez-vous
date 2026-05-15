from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .api.admin import router as admin_router
from .config import get_settings
from .connectors.whatsapp import router as whatsapp_router
from .connectors.viber import router as viber_router

settings = get_settings()
app = FastAPI(title='MarcheTamil AI Classifieds Monitor', version='1.0.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

settings.local_storage_dir.mkdir(parents=True, exist_ok=True)
app.mount('/media', StaticFiles(directory=settings.local_storage_dir), name='media')
app.include_router(admin_router)
app.include_router(whatsapp_router)
app.include_router(viber_router)


@app.get('/health')
def health() -> dict:
    return {
        'status': 'ok',
        'whatsapp_input_only': settings.whatsapp_input_only,
        'viber_input_only': settings.viber_input_only,
        'publishing_target': 'www.MarcheTamil.fr',
    }
