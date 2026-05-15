from .ai_extraction import ExtractedAd


class TranslationService:
    """Translation is performed during AI extraction and normalized here for downstream code."""

    def normalize_translations(self, extracted: ExtractedAd) -> dict[str, str | None]:
        return {
            'fr': extracted.description_fr or extracted.description,
            'en': extracted.description_en,
            'ta': extracted.description_ta or extracted.tamil_text,
            'original_language': extracted.original_language,
        }
