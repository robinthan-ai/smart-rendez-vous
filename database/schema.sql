CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TYPE input_source AS ENUM ('whatsapp', 'viber', 'manual_forward');
CREATE TYPE draft_status AS ENUM ('needs_review', 'ready_for_approval', 'approved', 'rejected', 'published', 'duplicate');
CREATE TYPE confidence_level AS ENUM ('low', 'medium', 'high');

CREATE TABLE IF NOT EXISTS raw_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source input_source NOT NULL,
    source_group_id TEXT,
    source_group_name TEXT,
    sender_display_name TEXT,
    sender_phone TEXT,
    message_text TEXT,
    original_language TEXT,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    provider_message_id TEXT UNIQUE,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ad_drafts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_message_id UUID REFERENCES raw_messages(id) ON DELETE SET NULL,
    status draft_status NOT NULL DEFAULT 'needs_review',
    confidence_level confidence_level NOT NULL DEFAULT 'low',
    confidence_score NUMERIC(4,3) NOT NULL DEFAULT 0,
    duplicate_score NUMERIC(4,3) NOT NULL DEFAULT 0,
    duplicate_of UUID REFERENCES ad_drafts(id) ON DELETE SET NULL,
    title TEXT,
    description TEXT,
    description_fr TEXT,
    description_en TEXT,
    description_ta TEXT,
    price TEXT,
    phone_number TEXT,
    city TEXT,
    category TEXT,
    original_language TEXT,
    tamil_text TEXT,
    normalized_fingerprint TEXT,
    missing_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
    ai_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    approved_at TIMESTAMPTZ,
    approved_by TEXT,
    published_at TIMESTAMPTZ,
    marchetamil_listing_id TEXT
);

CREATE TABLE IF NOT EXISTS image_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_message_id UUID REFERENCES raw_messages(id) ON DELETE CASCADE,
    ad_draft_id UUID REFERENCES ad_drafts(id) ON DELETE CASCADE,
    source_url TEXT,
    storage_url TEXT NOT NULL,
    mime_type TEXT,
    width INTEGER,
    height INTEGER,
    ai_generated BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS processing_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_message_id UUID REFERENCES raw_messages(id) ON DELETE CASCADE,
    ad_draft_id UUID REFERENCES ad_drafts(id) ON DELETE CASCADE,
    level TEXT NOT NULL DEFAULT 'info',
    event TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS publish_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ad_draft_id UUID NOT NULL REFERENCES ad_drafts(id) ON DELETE CASCADE,
    target TEXT NOT NULL DEFAULT 'www.MarcheTamil.fr',
    request_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    response_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    success BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS error_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source TEXT,
    raw_message_id UUID REFERENCES raw_messages(id) ON DELETE SET NULL,
    ad_draft_id UUID REFERENCES ad_drafts(id) ON DELETE SET NULL,
    error_type TEXT NOT NULL,
    error_message TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_raw_messages_source_received ON raw_messages(source, received_at DESC);
CREATE INDEX IF NOT EXISTS idx_ad_drafts_status_created ON ad_drafts(status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ad_drafts_fingerprint ON ad_drafts(normalized_fingerprint);
CREATE INDEX IF NOT EXISTS idx_image_assets_ad_draft ON image_assets(ad_draft_id);
