from datetime import datetime, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from ..database import get_db
from ..models.entities import AdDraft, DraftStatus, ProcessingLog
from ..schemas import ApproveRequest, DraftOut, DraftUpdate, RejectRequest
from ..services.publisher import MarcheTamilPublisher

router = APIRouter(prefix='/admin', tags=['admin'])
publisher = MarcheTamilPublisher()


def serialize_draft(draft: AdDraft) -> DraftOut:
    return DraftOut(
        id=draft.id,
        status=draft.status.value,
        confidence_level=draft.confidence_level.value,
        confidence_score=float(draft.confidence_score or 0),
        duplicate_score=float(draft.duplicate_score or 0),
        title=draft.title,
        description=draft.description,
        description_fr=draft.description_fr,
        description_en=draft.description_en,
        description_ta=draft.description_ta,
        price=draft.price,
        phone_number=draft.phone_number,
        city=draft.city,
        category=draft.category,
        original_language=draft.original_language,
        tamil_text=draft.tamil_text,
        missing_fields=draft.missing_fields or [],
        ai_notes=draft.ai_notes,
        created_at=draft.created_at,
        updated_at=draft.updated_at,
        marchetamil_listing_id=draft.marchetamil_listing_id,
        images=draft.images,
        original_message=draft.raw_message.message_text if draft.raw_message else None,
        source_group_name=draft.raw_message.source_group_name if draft.raw_message else None,
    )


@router.get('/drafts', response_model=list[DraftOut])
def list_drafts(status: str | None = None, db: Session = Depends(get_db)):
    query = db.query(AdDraft).options(joinedload(AdDraft.images), joinedload(AdDraft.raw_message)).order_by(AdDraft.created_at.desc())
    if status:
        query = query.filter(AdDraft.status == DraftStatus(status))
    return [serialize_draft(draft) for draft in query.limit(100).all()]


@router.get('/drafts/{draft_id}', response_model=DraftOut)
def get_draft(draft_id: UUID, db: Session = Depends(get_db)):
    draft = db.query(AdDraft).options(joinedload(AdDraft.images), joinedload(AdDraft.raw_message)).filter(AdDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail='Draft not found')
    return serialize_draft(draft)


@router.patch('/drafts/{draft_id}', response_model=DraftOut)
def update_draft(draft_id: UUID, update: DraftUpdate, db: Session = Depends(get_db)):
    draft = db.query(AdDraft).options(joinedload(AdDraft.images), joinedload(AdDraft.raw_message)).filter(AdDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail='Draft not found')
    for field, value in update.model_dump(exclude_unset=True).items():
        if field == 'status' and value:
            setattr(draft, field, DraftStatus(value))
        else:
            setattr(draft, field, value)
    db.add(ProcessingLog(ad_draft_id=draft.id, event='draft_updated_by_admin', details=update.model_dump(exclude_unset=True)))
    db.commit()
    db.refresh(draft)
    return serialize_draft(draft)


@router.post('/drafts/{draft_id}/approve', response_model=DraftOut)
async def approve_draft(draft_id: UUID, request: ApproveRequest, db: Session = Depends(get_db)):
    draft = db.query(AdDraft).options(joinedload(AdDraft.images), joinedload(AdDraft.raw_message)).filter(AdDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail='Draft not found')
    if draft.status == DraftStatus.duplicate:
        raise HTTPException(status_code=409, detail='Duplicate drafts cannot be approved without editing status')
    draft.status = DraftStatus.approved
    draft.approved_at = datetime.now(timezone.utc)
    draft.approved_by = request.approved_by
    await publisher.publish(db, draft)
    draft.status = DraftStatus.published
    db.commit()
    db.refresh(draft)
    return serialize_draft(draft)


@router.post('/drafts/{draft_id}/reject', response_model=DraftOut)
def reject_draft(draft_id: UUID, request: RejectRequest, db: Session = Depends(get_db)):
    draft = db.query(AdDraft).options(joinedload(AdDraft.images), joinedload(AdDraft.raw_message)).filter(AdDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail='Draft not found')
    draft.status = DraftStatus.rejected
    db.add(ProcessingLog(ad_draft_id=draft.id, event='draft_rejected_by_admin', details={'reason': request.reason}))
    db.commit()
    db.refresh(draft)
    return serialize_draft(draft)
