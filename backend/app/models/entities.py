import enum
import uuid
from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base


class InputSource(str, enum.Enum):
    whatsapp = 'whatsapp'
    viber = 'viber'
    manual_forward = 'manual_forward'


class DraftStatus(str, enum.Enum):
    needs_review = 'needs_review'
    ready_for_approval = 'ready_for_approval'
    approved = 'approved'
    rejected = 'rejected'
    published = 'published'
    duplicate = 'duplicate'


class ConfidenceLevel(str, enum.Enum):
    low = 'low'
    medium = 'medium'
    high = 'high'


class RawMessage(Base):
    __tablename__ = 'raw_messages'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source: Mapped[InputSource] = mapped_column(Enum(InputSource, name='input_source'), nullable=False)
    source_group_id: Mapped[str | None] = mapped_column(Text)
    source_group_name: Mapped[str | None] = mapped_column(Text)
    sender_display_name: Mapped[str | None] = mapped_column(Text)
    sender_phone: Mapped[str | None] = mapped_column(Text)
    message_text: Mapped[str | None] = mapped_column(Text)
    original_language: Mapped[str | None] = mapped_column(Text)
    received_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    provider_message_id: Mapped[str | None] = mapped_column(Text, unique=True)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    drafts: Mapped[list['AdDraft']] = relationship(back_populates='raw_message')
    images: Mapped[list['ImageAsset']] = relationship(back_populates='raw_message')


class AdDraft(Base):
    __tablename__ = 'ad_drafts'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    raw_message_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('raw_messages.id'))
    status: Mapped[DraftStatus] = mapped_column(Enum(DraftStatus, name='draft_status'), default=DraftStatus.needs_review)
    confidence_level: Mapped[ConfidenceLevel] = mapped_column(Enum(ConfidenceLevel, name='confidence_level'), default=ConfidenceLevel.low)
    confidence_score: Mapped[float] = mapped_column(Numeric(4, 3), default=0)
    duplicate_score: Mapped[float] = mapped_column(Numeric(4, 3), default=0)
    duplicate_of: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('ad_drafts.id'))
    title: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    description_fr: Mapped[str | None] = mapped_column(Text)
    description_en: Mapped[str | None] = mapped_column(Text)
    description_ta: Mapped[str | None] = mapped_column(Text)
    price: Mapped[str | None] = mapped_column(Text)
    phone_number: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(Text)
    original_language: Mapped[str | None] = mapped_column(Text)
    tamil_text: Mapped[str | None] = mapped_column(Text)
    normalized_fingerprint: Mapped[str | None] = mapped_column(Text)
    missing_fields: Mapped[list] = mapped_column(JSONB, default=list)
    ai_notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    approved_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True))
    approved_by: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True))
    marchetamil_listing_id: Mapped[str | None] = mapped_column(Text)

    raw_message: Mapped[RawMessage | None] = relationship(back_populates='drafts')
    images: Mapped[list['ImageAsset']] = relationship(back_populates='ad_draft')


class ImageAsset(Base):
    __tablename__ = 'image_assets'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    raw_message_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('raw_messages.id'))
    ad_draft_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('ad_drafts.id'))
    source_url: Mapped[str | None] = mapped_column(Text)
    storage_url: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str | None] = mapped_column(Text)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    ai_generated: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    raw_message: Mapped[RawMessage | None] = relationship(back_populates='images')
    ad_draft: Mapped[AdDraft | None] = relationship(back_populates='images')


class ProcessingLog(Base):
    __tablename__ = 'processing_logs'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    raw_message_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('raw_messages.id'))
    ad_draft_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('ad_drafts.id'))
    level: Mapped[str] = mapped_column(Text, default='info')
    event: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PublishLog(Base):
    __tablename__ = 'publish_logs'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ad_draft_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('ad_drafts.id'), nullable=False)
    target: Mapped[str] = mapped_column(Text, default='www.MarcheTamil.fr')
    request_payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    response_payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    success: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ErrorLog(Base):
    __tablename__ = 'error_logs'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source: Mapped[str | None] = mapped_column(Text)
    raw_message_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('raw_messages.id'))
    ad_draft_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('ad_drafts.id'))
    error_type: Mapped[str] = mapped_column(Text, nullable=False)
    error_message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
