"""Pontuação comercial e classificação das oportunidades de prospecção."""

from src.config import QUALIFYING_SCORE

DIRECT_CHANNELS: tuple[str, ...] = ("telefone", "whatsapp")


def score_lead(evidence: dict) -> tuple[int, list[str]]:
    """Aplica a rubrica de 0 a 100 e explica cada um dos cinco componentes."""
    notes: list[str] = []
    score = 0

    potential = evidence.get("return_potential", 0) or 0
    if potential in (10, 20, 30):
        score += potential
        notes.append(f"Retorno potencial de {potential} pontos.")
    else:
        notes.append("Retorno potencial não informado: 0 pontos.")

    reviews = evidence.get("reviews", 0) or 0
    rating = evidence.get("rating", 0.0) or 0.0
    if reviews >= 50 and rating >= 4.5:
        reputation = 20
        notes.append(f"Reputação: {reviews} avaliações e nota {rating:.1f} → 20 pontos.")
    elif 10 <= reviews <= 49 and rating >= 4.0:
        reputation = 15
        notes.append(f"Reputação: {reviews} avaliações e nota {rating:.1f} → 15 pontos.")
    elif 1 <= reviews <= 9:
        reputation = 10
        notes.append(f"Reputação: {reviews} avaliações → 10 pontos.")
    else:
        reputation = 0
        notes.append("Reputação: sem avaliações que atendam aos critérios → 0 pontos.")
    score += reputation

    if evidence.get("site_absence_confirmed", False):
        score += 20
        notes.append("Ausência de site confirmada: 20 pontos.")
    else:
        notes.append("Ausência de site não confirmada: 0 pontos.")

    channels = {
        str(channel).strip().lower() for channel in (evidence.get("contact_channels") or [])
    }
    direct = [channel for channel in DIRECT_CHANNELS if channel in channels]
    if not direct:
        notes.append("Sem telefone ou whatsapp verificados: 0 pontos de captação.")
    elif potential >= 20:
        score += 20
        notes.append(f"Canal direto ({', '.join(direct)}) e retorno {potential}: 20 pontos de captação.")
    elif potential == 10:
        score += 10
        notes.append(f"Canal direto ({', '.join(direct)}) e retorno 10: 10 pontos de captação.")
    else:
        notes.append(f"Canal direto ({', '.join(direct)}) sem retorno informado: 0 pontos de captação.")

    has_instagram = bool(evidence.get("has_instagram", False))
    if "telefone" in channels and "whatsapp" in channels and has_instagram:
        score += 10
        notes.append("Telefone, whatsapp e instagram verificados: 10 pontos de contato.")
    elif direct:
        score += 5
        notes.append(f"Contato direto ({', '.join(direct)}): 5 pontos de contato.")
    else:
        notes.append("Sem contato direto verificado: 0 pontos de contato.")

    return min(100, max(0, score)), notes


def classify(score: int) -> str:
    """Converte a pontuação em uma das quatro faixas da rubrica."""
    if score >= 80:
        return "excelente"
    if score >= 60:
        return "boa"
    if score >= 40:
        return "moderada"
    return "não priorizar"


def is_qualified(site_status: str, score: int) -> bool:
    """Apenas SEM SITE com pontuação mínima ocupa vaga principal."""
    return str(site_status or "").strip().upper() == "SEM SITE" and score >= QUALIFYING_SCORE
