"""Mensagens personalizadas de prospecção, em português brasileiro."""

import re
import unicodedata

# Argumentos por grupo de segmento: afirmações gerais sobre o ramo, nunca sobre a empresa.
_SEGMENT_HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (
        ("barbearia", "salao de beleza", "estetica", "tatuagem"),
        "o quanto agendamentos e uma boa vitrine dos trabalhos ajudam",
    ),
    (
        ("veterinaria", "pet shop"),
        "o quanto divulgar os serviços e facilitar agendamentos ajudam",
    ),
    (
        ("dentista", "clinica", "fisioterapia", "psicologo"),
        "o quanto transmitir confiança e facilitar agendamentos ajudam",
    ),
    (
        ("academia", "treinamento"),
        "o quanto mostrar a estrutura e facilitar matrículas ajudam",
    ),
    (
        ("oficina", "auto center", "condicionado", "refrigeracao"),
        "o quanto explicar os serviços e facilitar orçamentos ajudam",
    ),
    (
        ("imobiliaria", "corretor"),
        "o quanto divulgar imóveis e facilitar o contato ajudam",
    ),
    (
        (
            "restaurante",
            "pizzaria",
            "hamburgueria",
            "cafeteria",
            "doceria",
            "confeitaria",
        ),
        "o quanto um cardápio acessível e pedidos ou reservas fáceis ajudam",
    ),
    (
        ("loja", "floricultura"),
        "o quanto apresentar os produtos e facilitar o contato ajudam",
    ),
    (
        (
            "evento",
            "decoracao",
            "fotograf",
            "limpeza",
            "marcenaria",
            "vidracaria",
            "reforma",
            "construcao",
        ),
        "o quanto mostrar trabalhos e facilitar orçamentos ajudam",
    ),
    (
        ("escola", "curso"),
        "o quanto apresentar os cursos e facilitar inscrições ajudam",
    ),
)

_DEFAULT_HINT = "o quanto uma vitrine clara dos serviços e um contato fácil ajudam"


def _fold(value: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    without_punctuation = re.sub(r"[^a-z0-9\s]", " ", ascii_text.lower())
    return re.sub(r"\s+", " ", without_punctuation).strip()


def _segment_hint(segment: str) -> str:
    folded = _fold(segment)
    for keywords, hint in _SEGMENT_HINTS:
        if any(keyword in folded for keyword in keywords):
            return hint
    return _DEFAULT_HINT


def build_message(
    name: str, segment: str, opportunity: str, professional: str = "Christiano"
) -> str:
    """Monta uma abordagem curta em PT-BR, deixada para aprovação (sem envio)."""
    observed = opportunity.strip().rstrip(".")
    return "\n".join(
        (
            f"Olá, {name.strip()}!",
            f"Sou {professional}, desenvolvimento sites profissionais para negócios locais.",
            f"Quem atua com {segment.strip()} sabe {_segment_hint(segment)}.",
            f"Notei uma oportunidade: {observed}.",
            "Um site próprio organizaria essas informações e deixaria o contato mais simples.",
            "Fiquei curioso para saber como vocês mostram isso hoje.",
            "Quer que eu te mostre como poderia ficar?",
        )
    )
