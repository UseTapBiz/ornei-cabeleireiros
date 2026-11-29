"""Mensagens personalizadas de prospecção, em português brasileiro."""

import re
import unicodedata

from src.config import MISSING

# Argumentos por grupo de segmento: afirmações gerais sobre o ramo, nunca sobre a empresa.
# Palavras-chave são prefixos de token (também cobrem plurais e variantes como -ção/-ções).
_SEGMENT_HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (
        ("barbear", "salao", "saloes", "beleza", "estetic", "tatuag"),
        "o quanto agendamentos e uma boa vitrine dos trabalhos ajudam",
    ),
    (
        ("veterinari", "pet"),
        "o quanto divulgar os serviços e facilitar agendamentos ajudam",
    ),
    (
        ("dentist", "clinic", "fisioterap", "psicolog"),
        "o quanto transmitir confiança e facilitar agendamentos ajudam",
    ),
    (
        ("academi", "treinament"),
        "o quanto mostrar a estrutura e facilitar matrículas ajudam",
    ),
    (
        ("oficin", "auto center", "condicionad", "refrigerac"),
        "o quanto explicar os serviços e facilitar orçamentos ajudam",
    ),
    (
        ("imobiliar", "corretor"),
        "o quanto divulgar imóveis e facilitar o contato ajudam",
    ),
    (
        (
            "restaurant",
            "pizzari",
            "hamburgueri",
            "cafeteri",
            "doceri",
            "confeitari",
        ),
        "o quanto um cardápio acessível e pedidos ou reservas fáceis ajudam",
    ),
    (
        ("loj", "floricultur"),
        "o quanto apresentar os produtos e facilitar o contato ajudam",
    ),
    (
        (
            "event",
            "decorac",
            "fotograf",
            "limpez",
            "marcenari",
            "vidracari",
            "reform",
            "construc",
        ),
        "o quanto mostrar trabalhos e facilitar orçamentos ajudam",
    ),
    (
        ("escol", "curs"),
        "o quanto apresentar os cursos e facilitar inscrições ajudam",
    ),
)

_DEFAULT_HINT = "o quanto uma vitrine clara dos serviços e um contato fácil ajudam"


def _fold(value: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    without_punctuation = re.sub(r"[^a-z0-9\s]", " ", ascii_text.lower())
    return re.sub(r"\s+", " ", without_punctuation).strip()


def _matches_keywords(words: list[str], keywords: tuple[str, ...]) -> bool:
    for keyword in keywords:
        parts = keyword.split()
        for start in range(len(words) - len(parts) + 1):
            window = words[start : start + len(parts)]
            if all(word.startswith(part) for word, part in zip(window, parts)):
                return True
    return False


def _segment_hint(segment: str) -> str:
    words = _fold(segment).split()
    for keywords, hint in _SEGMENT_HINTS:
        if _matches_keywords(words, keywords):
            return hint
    return _DEFAULT_HINT


def build_message(
    name: str, segment: str, opportunity: str, professional: str = "Christiano"
) -> str:
    """Monta uma abordagem curta em PT-BR, deixada para aprovação (sem envio)."""
    observed = str(opportunity or "").strip().rstrip(".!?").strip()
    if observed == MISSING or not observed.strip(". "):
        observed = ""
    lines = [
        f"Olá, {name.strip()}!",
        f"Sou {professional}, desenvolvo sites profissionais para negócios locais.",
        f"Quem atua com {segment.strip()} sabe {_segment_hint(segment)}.",
    ]
    if observed:
        lines.append(f"Notei uma oportunidade: {observed}.")
    else:
        lines.append("Vale conferir como essas informações aparecem para quem procura o serviço.")
    lines.extend(
        (
            "Um site próprio organizaria essas informações e deixaria o contato mais simples.",
            "Fiquei curioso para saber como vocês mostram isso hoje.",
            "Quer que eu te mostre como poderia ficar?",
        )
    )
    return "\n".join(lines)
