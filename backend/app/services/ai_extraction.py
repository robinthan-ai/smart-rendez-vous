import json
from pydantic import BaseModel, Field
from openai import OpenAI
from ..config import get_settings


CATEGORIES = [
    'Immobilier', 'Véhicules', 'Emploi', 'Services', 'Électronique',
    'Maison', 'Mode', 'Alimentation', 'Événements', 'Autres'
]


class ExtractedAd(BaseModel):
    is_classified_ad: bool = False
    confidence_score: float = Field(default=0, ge=0, le=1)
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


class AIAdExtractionService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = OpenAI(api_key=self.settings.openai_api_key) if self.settings.openai_api_key else None

    def extract(self, message_text: str, media_captions: list[str] | None = None) -> ExtractedAd:
        captions = '\n'.join([caption for caption in media_captions or [] if caption])
        source_text = f'{message_text or ""}\n{captions}'.strip()
        if not source_text:
            return ExtractedAd(is_classified_ad=False, confidence_score=0, ai_notes='No text to analyze.')

        if self.client is None:
            return self._rule_based_fallback(source_text)

        prompt = f"""
You are the classifieds intake AI for www.MarcheTamil.fr.
Analyze WhatsApp/Viber input text in French, English, or Tamil.
Only identify classified ads. Ignore greetings, group conversations, jokes, spam, politics, and general chat.
If it is an ad, clean spelling/grammar, extract fields, translate Tamil into French and English, and keep useful Tamil text.
Choose exactly one category from: {', '.join(CATEGORIES)}.
Return compact JSON only.

Input:
{source_text}
""".strip()

        response = self.client.responses.create(
            model=self.settings.openai_model,
            input=prompt,
            text={
                'format': {
                    'type': 'json_schema',
                    'name': 'classified_ad_extraction',
                    'schema': ExtractedAd.model_json_schema(),
                    'strict': True,
                }
            },
        )
        data = json.loads(response.output_text)
        return ExtractedAd.model_validate(data)

    def _rule_based_fallback(self, text: str) -> ExtractedAd:
        lower = text.lower()
        ad_terms = ['à vendre', 'vente', 'prix', '€', 'euro', 'urgent', 'call', 'contact', 'available', 'for sale', 'விற்பனை']
        is_ad = any(term in lower for term in ad_terms)
        confidence = 0.55 if is_ad else 0.15
        return ExtractedAd(
            is_classified_ad=is_ad,
            confidence_score=confidence,
            title=text[:80].strip(),
            description=text.strip(),
            description_fr=text.strip(),
            category='Autres',
            original_language='unknown',
            missing_fields=['price', 'city', 'phone_number'],
            ai_notes='Rule-based fallback used because OPENAI_API_KEY is not configured.',
        )
