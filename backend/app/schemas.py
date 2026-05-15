from datetime import datetime
from typing import Any
from uuid import UUID
from pydantic import BaseModel, Field


class IncomingMedia(BaseModel):
    url: str | None = None
    media_id: str | None = None
    mime_type: str | None = None
    caption: str | None = None


class IncomingMessage(BaseModel):
    provider_message_id: str | None = None
    source_group_id: str | None = None
    source_group_name: str | None = None
    sender_display_name: str | None = None
    sender_phone: str | None = None
    message_text: str | None = None
    media: list[IncomingMedia] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)


class ImageAssetOut(BaseModel):
    id: UUID
    storage_url: str
    source_url: str | None = None
    mime_type: str | None = None
    ai_generated: bool

    model_config = {'from_attributes': True}


class DraftOut(BaseModel):
    id: UUID
    status: str
    confidence_level: str
    confidence_score: float
    duplicate_score: float
    title: str | None = None
    description: str | None = None
    description_fr: str | None = None
    description_en: str | None = None
    description_ta: str | None = None
    price: str | None = None
    phone_number: str | None = None
    city: str | None = None
    category: str | None = None
    original_language: str | None = None
    tamil_text: str | None = None
    missing_fields: list[str] = Field(default_factory=list)
    ai_notes: str | None = None
    created_at: datetime
    updated_at: datetime
    marchetamil_listing_id: str | None = None
    images: list[ImageAssetOut] = Field(default_factory=list)
    original_message: str | None = None
    source_group_name: str | None = None


class DraftUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    description_fr: str | None = None
    description_en: str | None = None
    description_ta: str | None = None
    price: str | None = None
    phone_number: str | None = None
    city: str | None = None
    category: str | None = None
    tamil_text: str | None = None
    status: str | None = None


class ApproveRequest(BaseModel):
    approved_by: str = 'admin'


class RejectRequest(BaseModel):
    reason: str | None = None
