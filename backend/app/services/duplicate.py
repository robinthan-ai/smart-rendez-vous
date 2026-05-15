import hashlib
import re
from difflib import SequenceMatcher
from sqlalchemy.orm import Session
from ..models.entities import AdDraft


def normalize_for_duplicate(*parts: str | None) -> str:
    text = ' '.join([part or '' for part in parts]).lower()
    text = re.sub(r'\+?\d[\d\s().-]{6,}', ' PHONE ', text)
    text = re.sub(r'[^a-z0-9\u0b80-\u0bff€]+', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def fingerprint(normalized: str) -> str:
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


class DuplicateDetectionService:
    def find_duplicate(self, db: Session, draft: AdDraft) -> tuple[AdDraft | None, float]:
        normalized = normalize_for_duplicate(draft.title, draft.description, draft.price, draft.city, draft.phone_number)
        draft.normalized_fingerprint = fingerprint(normalized)

        if not normalized:
            return None, 0

        exact = db.query(AdDraft).filter(
            AdDraft.normalized_fingerprint == draft.normalized_fingerprint,
            AdDraft.id != draft.id,
        ).first()
        if exact:
            return exact, 1

        recent = db.query(AdDraft).order_by(AdDraft.created_at.desc()).limit(100).all()
        best_match = None
        best_score = 0.0
        for existing in recent:
            if existing.id == draft.id:
                continue
            existing_norm = normalize_for_duplicate(
                existing.title, existing.description, existing.price, existing.city, existing.phone_number
            )
            score = SequenceMatcher(None, normalized, existing_norm).ratio()
            if score > best_score:
                best_match = existing
                best_score = score
        return (best_match, best_score) if best_score >= 0.86 else (None, best_score)
