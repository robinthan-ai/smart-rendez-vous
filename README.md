# MarcheTamil AI Classifieds Monitor

AI-assisted moderation system for collecting classified ads from WhatsApp and Viber input channels and publishing approved ads **only** to [www.MarcheTamil.fr](https://www.MarcheTamil.fr).

> Important: WhatsApp and Viber are input-only sources. This project does not send, repost, or publish anything back to WhatsApp or Viber.

## What the app does

1. Receives WhatsApp/Viber group messages or private bot forwards.
2. Uses AI to detect whether the message is a classified ad.
3. Extracts title, description, price, phone number, city, category, images, and original language.
4. Cleans grammar/spelling and translates between French, English, and Tamil when needed.
5. Downloads attached images or generates an AI image placeholder request when no image exists.
6. Detects duplicate ads before moderation.
7. Shows a draft in an admin dashboard.
8. Admin can approve, edit, or reject.
9. Approved ads are published only to www.MarcheTamil.fr through the publishing API client.

## Project structure

```text
backend/                 FastAPI backend
  app/
    api/                 Admin, webhook, publishing API routes
    connectors/          WhatsApp and Viber input adapters
    models/              SQLAlchemy database models
    services/            AI, translation, images, duplicates, publishing
    main.py              FastAPI application entrypoint
frontend/                React admin dashboard
  src/
    App.jsx              Moderation UI
    api.js               Backend API client
    main.jsx             React bootstrap
database/schema.sql      PostgreSQL schema
.env.example             Environment variable template
```

## Architecture

```text
WhatsApp/Viber message
  -> input webhook or private bot forward
  -> raw_messages table
  -> OpenAI classification/extraction
  -> image download / generated-image request
  -> duplicate detection
  -> ad_drafts table
  -> admin dashboard moderation
  -> MarcheTamil.fr publishing client
  -> publish_logs table
```

## Setup

### 1. Configure environment

```bash
cp .env.example .env
```

Fill in required values:

- `DATABASE_URL`
- `OPENAI_API_KEY`
- `MARCHETAMIL_API_BASE_URL`
- `MARCHETAMIL_API_KEY`
- WhatsApp/Viber webhook secrets if enabled
- S3/Supabase storage credentials if using remote storage

### 2. Create the database

```bash
psql "$DATABASE_URL" -f database/schema.sql
```

### 3. Run the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 4. Run the admin dashboard

```bash
cd frontend
npm install
npm run dev
```

The dashboard expects `VITE_API_BASE_URL=http://localhost:8000` unless changed.

## WhatsApp connector

Preferred production path: WhatsApp Business Platform webhooks where available.

Limitations: WhatsApp group monitoring is restricted by Meta's policies and product capabilities. If direct group access is not available, use the fallback flow:

1. Admin forwards the group message and image to a private WhatsApp bot/contact.
2. The bot sends the forwarded content to `/webhooks/whatsapp/forwarded`.
3. The backend extracts the ad and creates a dashboard draft.

For local/testing environments, Baileys can be used as an experimental bridge, but it should be treated as a test connector and reviewed against WhatsApp terms before production use.

## Viber connector

Preferred production path: Viber Bot API webhook.

If group access is limited, add the bot privately and forward messages/images to it. The webhook endpoint `/webhooks/viber` accepts forwarded message events and creates moderation drafts.

## Safety rules implemented

- WhatsApp and Viber routes are input-only.
- No backend route calls a WhatsApp/Viber send-message API.
- Publishing is isolated in `MarcheTamilPublisher` and targets only the configured MarcheTamil.fr API.
- Every approval creates logs and stores a publication response.
- Low-confidence or duplicate-looking ads remain in review.

## API summary

- `POST /webhooks/whatsapp` - WhatsApp input webhook.
- `POST /webhooks/whatsapp/forwarded` - fallback private-bot input.
- `POST /webhooks/viber` - Viber input webhook.
- `GET /admin/drafts` - list ad drafts.
- `GET /admin/drafts/{draft_id}` - view one draft.
- `PATCH /admin/drafts/{draft_id}` - edit draft.
- `POST /admin/drafts/{draft_id}/approve` - publish to MarcheTamil.fr.
- `POST /admin/drafts/{draft_id}/reject` - reject draft.
- `GET /health` - health check.

## AI behavior

The extraction service asks OpenAI to return strict JSON with:

- `is_classified_ad`
- `confidence_score`
- `title`
- `description`
- `translations.fr`
- `translations.en`
- `translations.ta`
- `price`
- `phone_number`
- `city`
- `category`
- `original_language`
- `missing_fields`

High-confidence drafts are marked `ready_for_approval`; low-confidence drafts are marked `needs_review`.

## Deployment notes

- Put the backend behind HTTPS before enabling webhooks.
- Configure webhook signature validation secrets.
- Use S3 or Supabase Storage for durable image storage.
- Keep `MARCHETAMIL_DRY_RUN=true` until the MarcheTamil.fr publishing endpoint is ready.
- Add observability around the `error_logs`, `processing_logs`, and `publish_logs` tables.
