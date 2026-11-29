"""Normalização e validação dos leads coletados."""

import re
import unicodedata

from src.config import MISSING

TEXT_FIELDS: tuple[str, ...] = (
    "nome",
    "segmento",
    "cidade",
    "bairro",
    "endereco",
    "telefone",
    "whatsapp",
    "instagram",
    "facebook",
    "maps_url",
    "site_proprio",
    "site_status",
    "oportunidade",
)


def _text(raw: object) -> str:
    if raw is None:
        return MISSING
    value = str(raw).strip()
    return value or MISSING


def _fold(value: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    without_punctuation = re.sub(r"[^a-z0-9\s]", "", ascii_text.lower())
    return re.sub(r"\s+", " ", without_punctuation).strip()


def normalize_phone(raw: str | None) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) not in (10, 11) or not 11 <= int(digits[:2]) <= 99:
        return MISSING
    if len(digits) == 11:
        if digits[2] != "9":
            return MISSING
        return f"({digits[:2]}) {digits[2:7]}-{digits[7:]}"
    return f"({digits[:2]}) {digits[2:6]}-{digits[6:]}"


def normalize_key(name: str, phone: str, city: str) -> str:
    parts = [_fold(name or "")]
    normalized_phone = normalize_phone(phone)
    if normalized_phone != MISSING:
        parts.append(re.sub(r"\D", "", normalized_phone))
    parts.append(_fold(city or ""))
    return "|".join(parts)


def validate_lead(raw: dict) -> tuple[dict, list[str]]:
    clean = {field: _text(raw.get(field)) for field in TEXT_FIELDS}
    clean.update({key: value for key, value in raw.items() if key not in TEXT_FIELDS})
    clean["telefone"] = normalize_phone(clean["telefone"])
    clean["whatsapp"] = normalize_phone(clean["whatsapp"])

    errors = []
    if clean["nome"] == MISSING:
        errors.append("nome_ausente")
    return clean, errors
