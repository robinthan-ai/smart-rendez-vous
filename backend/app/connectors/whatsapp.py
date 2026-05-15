from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.entities import InputSource
from ..schemas import IncomingMedia, IncomingMessage
from ..services.pipeline import IntakePipeline
from ..config import get_settings

router = APIRouter(prefix='/webhooks/whatsapp', tags=['whatsapp-input'])
pipeline = IntakePipeline()


@router.get('')
def verify(mode: str = Query(alias='hub.mode'), token: str = Query(alias='hub.verify_token'), challenge: str = Query(alias='hub.challenge')):
    settings = get_settings()
    if mode == 'subscribe' and token == settings.whatsapp_verify_token:
        return int(challenge) if challenge.isdigit() else challenge
    raise HTTPException(status_code=403, detail='Invalid WhatsApp verification token')


@router.post('')
async def receive_whatsapp(request: Request, db: Session = Depends(get_db)):
    payload = await request.json()
    messages = _parse_meta_payload(payload)
    created = []
    for message in messages:
        draft = await pipeline.process(db, InputSource.whatsapp, message)
        if draft:
            created.append(str(draft.id))
    return {'input_only': True, 'published_to_whatsapp': False, 'created_drafts': created}


@router.post('/forwarded')
async def receive_forwarded(message: IncomingMessage, db: Session = Depends(get_db)):
    draft = await pipeline.process(db, InputSource.manual_forward, message)
    return {'input_only': True, 'published_to_whatsapp': False, 'draft_id': str(draft.id) if draft else None}


def _parse_meta_payload(payload: dict) -> list[IncomingMessage]:
    parsed: list[IncomingMessage] = []
    for entry in payload.get('entry', []):
        for change in entry.get('changes', []):
            value = change.get('value', {})
            contacts = {contact.get('wa_id'): contact.get('profile', {}).get('name') for contact in value.get('contacts', [])}
            for item in value.get('messages', []):
                media = []
                text = item.get('text', {}).get('body') or item.get('image', {}).get('caption') or item.get('video', {}).get('caption')
                if 'image' in item:
                    image = item['image']
                    media.append(IncomingMedia(media_id=image.get('id'), mime_type=image.get('mime_type'), caption=image.get('caption')))
                parsed.append(IncomingMessage(
                    provider_message_id=item.get('id'),
                    source_group_id=value.get('metadata', {}).get('phone_number_id'),
                    source_group_name='WhatsApp Business input',
                    sender_display_name=contacts.get(item.get('from')),
                    sender_phone=item.get('from'),
                    message_text=text,
                    media=media,
                    payload=payload,
                ))
    return parsed
