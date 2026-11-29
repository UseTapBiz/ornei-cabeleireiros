"""Constantes compartilhadas do agente de prospecção."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    BRASILIA_TZ = ZoneInfo("America/Sao_Paulo")
except ZoneInfoNotFoundError:  # sistemas sem banco de fusos horários instalado
    BRASILIA_TZ = timezone(timedelta(hours=-3), "America/Sao_Paulo")


def as_brasilia(value: datetime) -> datetime:
    """Interpreta valores ingênuos como hora de Brasília e converte os demais."""
    if value.tzinfo is None:
        return value.replace(tzinfo=BRASILIA_TZ)
    return value.astimezone(BRASILIA_TZ)


COLUMNS: tuple[str, ...] = (
    "ID",
    "Data da prospecção",
    "Nome da empresa",
    "Segmento",
    "Cidade",
    "Bairro",
    "Endereço completo",
    "Telefone",
    "WhatsApp",
    "Instagram",
    "Facebook",
    "Link do Google Maps",
    "Site próprio",
    "Situação do site",
    "Nota no Google",
    "Quantidade de avaliações",
    "Principal oportunidade identificada",
    "Sugestão de site para a empresa",
    "Pontuação comercial",
    "Classificação da oportunidade",
    "Mensagem personalizada",
    "Status da prospecção",
    "Data do último contato",
    "Observações",
)

CITIES: tuple[str, ...] = (
    "Porto Alegre",
    "Canoas",
    "Esteio",
    "Sapucaia do Sul",
    "São Leopoldo",
    "Novo Hamburgo",
    "Gravataí",
    "Cachoeirinha",
    "Alvorada",
    "Viamão",
    "Guaíba",
    "Eldorado do Sul",
    "Campo Bom",
    "Sapiranga",
)

SEGMENTS_HIGH: tuple[str, ...] = (
    "barbearias",
    "salões de beleza",
    "clínicas odontológicas e dentistas",
    "clínicas de estética",
    "clínicas de fisioterapia",
    "psicólogos e consultórios particulares",
    "studios de tatuagem",
    "clínicas veterinárias",
    "pet shops",
    "academias e studios de treinamento",
    "oficinas mecânicas",
    "auto centers",
    "empresas de ar-condicionado e refrigeração",
    "imobiliárias e corretores independentes",
)

SEGMENTS_MEDIUM: tuple[str, ...] = (
    "restaurantes",
    "pizzarias",
    "hamburguerias",
    "cafeterias",
    "docerias e confeitarias",
    "lojas de roupas",
    "lojas de calçados",
    "lojas de móveis",
    "floriculturas",
    "empresas de eventos e decoração",
    "fotógrafos e estúdios fotográficos",
    "empresas de limpeza e higienização",
    "marcenarias",
    "vidraçarias",
    "empresas de reformas e construção",
    "escolas particulares e cursos profissionalizantes",
)

STATUSES: tuple[str, ...] = (
    "Novo lead",
    "Aguardando aprovação",
    "Aprovado para contato",
    "Contatado",
    "Respondeu",
    "Interessado",
    "Reunião agendada",
    "Proposta enviada",
    "Cliente fechado",
    "Sem interesse",
    "Não contatar",
)

MISSING: str = "Não encontrado"
INITIAL_STATUS: str = "Aguardando aprovação"
QUALIFYING_SCORE: int = 60
MAX_LEADS: int = 10

WORKBOOK: Path = Path(__file__).resolve().parent.parent / "prospeccao.xlsx"
HANDOFF: Path = Path(__file__).resolve().parent.parent / "data" / "handoff.json"
REPORT_DIR: Path = Path(__file__).resolve().parent.parent / "relatorios"
