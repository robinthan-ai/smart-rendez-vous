from datetime import datetime, timezone
import httpx
from sqlalchemy.orm import Session
from ..config import get_settings
from ..models.entities import AdDraft, PublishLog


class MarcheTamilPublisher:
    """Publishes approved ads only to www.MarcheTamil.fr."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def build_payload(self, draft: AdDraft) -> dict:
        return {
            'title': draft.title,
            'description': draft.description_fr or draft.description or draft.description_en or draft.description_ta,
            'translations': {
                'fr': draft.description_fr,
                'en': draft.description_en,
                'ta': draft.description_ta,
            },
            'price': draft.price,
            'phone_number': draft.phone_number,
            'city': draft.city,
            'category': draft.category,
            'source': 'ai_moderated_whatsapp_viber_input',
            'images': [image.storage_url for image in draft.images],
        }

    async def publish(self, db: Session, draft: AdDraft) -> dict:
        payload = self.build_payload(draft)

        if self.settings.marchetamil_dry_run:
            response_payload = {
                'dry_run': True,
                'listing_id': f'dry-run-{draft.id}',
                'message': 'Dry run enabled; no external publication was made.',
            }
            self._record(db, draft, payload, response_payload, True)
            return response_payload

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f'{self.settings.marchetamil_api_base_url.rstrip("/")}/classifieds',
                headers={'Authorization': f'Bearer {self.settings.marchetamil_api_key}'},
                json=payload,
            )
            response.raise_for_status()
            response_payload = response.json()
            self._record(db, draft, payload, response_payload, True)
            return response_payload

    def _record(self, db: Session, draft: AdDraft, payload: dict, response_payload: dict, success: bool) -> None:
        draft.marchetamil_listing_id = str(response_payload.get('listing_id') or response_payload.get('id') or '')
        draft.published_at = datetime.now(timezone.utc)
        log = PublishLog(
            ad_draft_id=draft.id,
            request_payload=payload,
            response_payload=response_payload,
            success=success,
        )
        db.add(log)
        db.commit()
