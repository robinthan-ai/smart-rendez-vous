from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.entities import InputSource
from ..schemas import IncomingMedia, IncomingMessage
from ..services.pipeline import IntakePipeline

router = APIRouter(prefix='/webhooks/viber', tags=['viber-input'])
pipeline = IntakePipeline()


@router.post('')
async def receive_viber(request: Request, db: Session = Depends(get_db)):
    payload = await request.json()
    message = _parse_viber_payload(payload)
    draft = await pipeline.process(db, InputSource.viber, message) if message else None
    return {'input_only': True, 'published_to_viber': False, 'draft_id': str(draft.id) if draft else None}


def _parse_viber_payload(payload: dict) -> IncomingMessage | None:
    if payload.get('event') not in {'message', 'conversation_started'}:
        return None
    sender = payload.get('sender', {})
    message = payload.get('message', {})
    media = []
    if message.get('media'):
        media.append(IncomingMedia(url=message.get('media'), mime_type=message.get('type'), caption=message.get('text')))
    return IncomingMessage(
        provider_message_id=payload.get('message_token'),
        source_group_id=payload.get('chat_hostname') or sender.get('id'),
        source_group_name=payload.get('chat_hostname') or 'Viber input',
        sender_display_name=sender.get('name'),
        message_text=message.get('text'),
        media=media,
        payload=payload,
    )
