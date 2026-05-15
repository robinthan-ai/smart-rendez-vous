from sqlalchemy.orm import Session
from ..models.entities import AdDraft, ConfidenceLevel, DraftStatus, ImageAsset, InputSource, ProcessingLog, RawMessage
from ..schemas import IncomingMessage
from .ai_extraction import AIAdExtractionService
from .duplicate import DuplicateDetectionService
from .image_service import ImageService
from .translation import TranslationService


class IntakePipeline:
    def __init__(self) -> None:
        self.ai = AIAdExtractionService()
        self.duplicates = DuplicateDetectionService()
        self.images = ImageService()
        self.translation = TranslationService()

    async def process(self, db: Session, source: InputSource, message: IncomingMessage) -> AdDraft | None:
        raw = RawMessage(
            source=source,
            source_group_id=message.source_group_id,
            source_group_name=message.source_group_name,
            sender_display_name=message.sender_display_name,
            sender_phone=message.sender_phone,
            message_text=message.message_text,
            provider_message_id=message.provider_message_id,
            payload=message.payload,
        )
        db.add(raw)
        db.flush()

        extracted = self.ai.extract(message.message_text or '', [media.caption or '' for media in message.media])
        db.add(ProcessingLog(raw_message_id=raw.id, event='ai_extraction_completed', details=extracted.model_dump()))

        if not extracted.is_classified_ad:
            db.add(ProcessingLog(raw_message_id=raw.id, event='ignored_non_classified_message', details={'confidence': extracted.confidence_score}))
            db.commit()
            return None

        translations = self.translation.normalize_translations(extracted)
        confidence_level = self._confidence_level(extracted.confidence_score)
        status = DraftStatus.ready_for_approval if confidence_level == ConfidenceLevel.high else DraftStatus.needs_review
        draft = AdDraft(
            raw_message_id=raw.id,
            status=status,
            confidence_level=confidence_level,
            confidence_score=extracted.confidence_score,
            title=extracted.title,
            description=extracted.description,
            description_fr=translations['fr'],
            description_en=translations['en'],
            description_ta=translations['ta'],
            price=extracted.price,
            phone_number=extracted.phone_number,
            city=extracted.city,
            category=extracted.category,
            original_language=extracted.original_language,
            tamil_text=extracted.tamil_text,
            missing_fields=extracted.missing_fields,
            ai_notes=extracted.ai_notes,
        )
        db.add(draft)
        db.flush()

        for media in message.media:
            storage_url = None
            if media.url:
                storage_url = await self.images.download(media.url, media.mime_type)
            if storage_url:
                db.add(ImageAsset(
                    raw_message_id=raw.id,
                    ad_draft_id=draft.id,
                    source_url=media.url,
                    storage_url=storage_url,
                    mime_type=media.mime_type,
                ))

        db.flush()
        db.refresh(draft)
        if not draft.images:
            placeholder = await self.images.create_generated_placeholder(draft.title or draft.description or 'Classified ad')
            db.add(ImageAsset(raw_message_id=raw.id, ad_draft_id=draft.id, storage_url=placeholder, mime_type='image/svg+xml', ai_generated=True))

        duplicate, score = self.duplicates.find_duplicate(db, draft)
        draft.duplicate_score = score
        if duplicate:
            draft.duplicate_of = duplicate.id
            draft.status = DraftStatus.duplicate

        db.add(ProcessingLog(raw_message_id=raw.id, ad_draft_id=draft.id, event='draft_created', details={'status': draft.status.value}))
        db.commit()
        db.refresh(draft)
        return draft

    def _confidence_level(self, score: float) -> ConfidenceLevel:
        if score >= 0.82:
            return ConfidenceLevel.high
        if score >= 0.55:
            return ConfidenceLevel.medium
        return ConfidenceLevel.low
