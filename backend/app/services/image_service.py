import base64
import mimetypes
import uuid
from pathlib import Path
import httpx
from openai import OpenAI
from ..config import get_settings


class ImageService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.settings.local_storage_dir.mkdir(parents=True, exist_ok=True)
        self.openai_client = OpenAI(api_key=self.settings.openai_api_key) if self.settings.openai_api_key else None

    async def download(self, url: str, mime_type: str | None = None) -> str:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url)
            response.raise_for_status()
            content_type = mime_type or response.headers.get('content-type', 'image/jpeg')
            extension = mimetypes.guess_extension(content_type.split(';')[0]) or '.jpg'
            filename = f'{uuid.uuid4()}{extension}'
            path = self.settings.local_storage_dir / filename
            path.write_bytes(response.content)
            return f'{self.settings.public_base_url}/media/{filename}'

    async def create_generated_placeholder(self, prompt: str) -> str:
        if self.openai_client is not None:
            response = self.openai_client.images.generate(
                model=self.settings.openai_image_model,
                prompt=f'Clean classified-ad product/service image for MarcheTamil.fr, no text overlay: {prompt}',
                size='1024x1024',
            )
            image_b64 = response.data[0].b64_json
            if image_b64:
                filename = f'ai-generated-{uuid.uuid4()}.png'
                path = self.settings.local_storage_dir / filename
                path.write_bytes(base64.b64decode(image_b64))
                return f'{self.settings.public_base_url}/media/{filename}'

        filename = f'ai-placeholder-{uuid.uuid4()}.svg'
        path = self.settings.local_storage_dir / filename
        escaped = prompt.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')[:220]
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800">
<rect width="1200" height="800" fill="#f3f4f6"/>
<rect x="80" y="80" width="1040" height="640" rx="40" fill="#ffffff" stroke="#d1d5db" stroke-width="8"/>
<text x="600" y="340" font-family="Arial" font-size="56" text-anchor="middle" fill="#111827">MarcheTamil.fr</text>
<text x="600" y="430" font-family="Arial" font-size="34" text-anchor="middle" fill="#4b5563">Image IA fallback</text>
<text x="600" y="500" font-family="Arial" font-size="24" text-anchor="middle" fill="#6b7280">{escaped}</text>
</svg>"""
        path.write_text(svg, encoding='utf-8')
        return f'{self.settings.public_base_url}/media/{filename}'

    async def save_base64(self, data_uri: str, mime_type: str | None = None) -> str:
        header, encoded = data_uri.split(',', 1) if ',' in data_uri else ('', data_uri)
        guessed_mime = mime_type or (header.split(';')[0].replace('data:', '') if header.startswith('data:') else 'image/jpeg')
        extension = mimetypes.guess_extension(guessed_mime) or '.jpg'
        filename = f'{uuid.uuid4()}{extension}'
        path = Path(self.settings.local_storage_dir) / filename
        path.write_bytes(base64.b64decode(encoded))
        return f'{self.settings.public_base_url}/media/{filename}'
