"""Leitura e escrita da planilha local de prospecção."""

import re
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from src.config import BRASILIA_TZ, COLUMNS, INITIAL_STATUS, MISSING, as_brasilia
from src.validate import normalize_key

SHEETS: tuple[str, ...] = ("Prospecção", "Secundários", "Relatórios")
DATA_SHEETS: tuple[str, ...] = SHEETS[:2]
REPORT_SHEET: str = SHEETS[2]
NO_SITE: str = "SEM SITE"
FILTER_REF: str = f"A1:{get_column_letter(len(COLUMNS))}1"
REPORT_COLUMNS: tuple[str, ...] = (
    "Data da execução",
    "Pesquisadas",
    "Sem site",
    "Qualificadas",
    "Descartadas",
    "Média de pontuação",
    "Top 1",
    "Pontuação top 1",
    "Top 2",
    "Pontuação top 2",
    "Top 3",
    "Pontuação top 3",
)
REPORT_FILTER_REF: str = f"A1:{get_column_letter(len(REPORT_COLUMNS))}1"
ID_PATTERN = re.compile(r"^P-(\d+)$")
KEY_PATTERN = re.compile(r"^\s*key=([^;]*)(?:;\s*)?")

# As abas usam os nomes das colunas; o pipeline também pode entregar chaves curtas.
_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "Nome da empresa": ("nome",),
    "Segmento": ("segmento",),
    "Cidade": ("cidade",),
    "Bairro": ("bairro",),
    "Endereço completo": ("endereco",),
    "Telefone": ("telefone",),
    "WhatsApp": ("whatsapp",),
    "Instagram": ("instagram",),
    "Facebook": ("facebook",),
    "Link do Google Maps": ("maps_url",),
    "Site próprio": ("site_proprio",),
    "Situação do site": ("site_status",),
    "Nota no Google": ("nota",),
    "Quantidade de avaliações": ("avaliacoes",),
    "Principal oportunidade identificada": ("oportunidade",),
    "Sugestão de site para a empresa": ("sugestao_site",),
    "Pontuação comercial": ("pontuacao", "score"),
    "Classificação da oportunidade": ("classificacao",),
    "Mensagem personalizada": ("mensagem",),
    "Observações": ("justificativas",),
}


def _text(value: object) -> str:
    """Converte um valor para texto, usando o sentinela quando ele está vazio."""
    if isinstance(value, (list, tuple)):
        text = " ".join(str(item).strip() for item in value if item is not None).strip()
    elif value is None:
        text = ""
    else:
        text = str(value).strip()
    return text or MISSING


def _field(lead: dict, column: str) -> object:
    """Lê uma coluna do lead aceitando o nome da coluna ou seu alias curto."""
    for key in (column, *_FIELD_ALIASES.get(column, ())):
        if key in lead:
            value = lead[key]
            if isinstance(value, (list, tuple)):
                joined = _text(value)
                if joined != MISSING:
                    return joined
            elif value is not None and str(value).strip():
                return value
    return MISSING


def _stored_key(notes: object) -> str | None:
    """Extrai a chave gravada no prefixo `key=` de Observações."""
    match = KEY_PATTERN.match(str(notes or ""))
    if match and match.group(1).strip():
        return match.group(1).strip()
    return None


def _lead_key(lead: dict) -> str:
    return normalize_key(
        _text(_field(lead, "Nome da empresa")),
        _text(_field(lead, "Telefone")),
        _text(_field(lead, "Cidade")),
    )


def _existing_keys(wb: Workbook) -> set[str]:
    """Reúne chaves gravadas e chaves calculadas das duas abas de leads."""
    keys: set[str] = set()
    name_column = COLUMNS.index("Nome da empresa")
    phone_column = COLUMNS.index("Telefone")
    city_column = COLUMNS.index("Cidade")
    notes_column = COLUMNS.index("Observações")
    for sheet_name in DATA_SHEETS:
        for row in wb[sheet_name].iter_rows(min_row=2, values_only=True):
            if not any(value is not None and str(value).strip() for value in row):
                continue
            stored = _stored_key(row[notes_column] if len(row) > notes_column else None)
            if stored:
                keys.add(stored)
            keys.add(
                normalize_key(
                    _text(row[name_column] if len(row) > name_column else None),
                    _text(row[phone_column] if len(row) > phone_column else None),
                    _text(row[city_column] if len(row) > city_column else None),
                )
            )
    return keys


def _next_id_number(wb: Workbook) -> int:
    """Descobre o maior ID já usado nas abas de leads."""
    greatest = 0
    for sheet_name in DATA_SHEETS:
        for row in wb[sheet_name].iter_rows(min_row=2, values_only=True):
            match = ID_PATTERN.match(str(row[0]).strip()) if row and row[0] is not None else None
            if match:
                greatest = max(greatest, int(match.group(1)))
    return greatest + 1


def _target_sheet(lead: dict) -> str:
    site_status = _text(_field(lead, "Situação do site"))
    # Sem informação de site não há evidência de site próprio; o valor gravado segue MISSING.
    if site_status == MISSING or site_status.strip().upper() == NO_SITE:
        return DATA_SHEETS[0]
    return DATA_SHEETS[1]


def _write_header(ws: Worksheet, columns: tuple[str, ...], filter_ref: str) -> None:
    for column, title in enumerate(columns, start=1):
        ws.cell(row=1, column=column, value=title)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = filter_ref


def _sheet_layout(sheet_name: str) -> tuple[tuple[str, ...], str]:
    if sheet_name == REPORT_SHEET:
        return REPORT_COLUMNS, REPORT_FILTER_REF
    return COLUMNS, FILTER_REF


def init_workbook(path: Path) -> None:
    """Cria a planilha com as abas esperadas, sem apagar dados já gravados."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        wb = load_workbook(path)
        changed = False
        try:
            for sheet_name in SHEETS:
                if sheet_name not in wb.sheetnames:
                    wb.create_sheet(sheet_name)
                    changed = True
                columns, filter_ref = _sheet_layout(sheet_name)
                ws = wb[sheet_name]
                if all(cell.value is None for cell in ws[1]):
                    _write_header(ws, columns, filter_ref)
                    changed = True
                else:
                    if ws.freeze_panes != "A2":
                        ws.freeze_panes = "A2"
                        changed = True
                    if ws.auto_filter.ref != filter_ref:
                        ws.auto_filter.ref = filter_ref
                        changed = True
            if changed:
                wb.save(path)
        finally:
            wb.close()
        return

    wb = Workbook()
    wb.remove(wb.active)
    for sheet_name in SHEETS:
        ws = wb.create_sheet(sheet_name)
        columns, filter_ref = _sheet_layout(sheet_name)
        _write_header(ws, columns, filter_ref)
    wb.save(path)
    wb.close()


def read_rows(path: Path) -> list[dict]:
    """Devolve um dict por linha da aba principal, ignorando cabeçalho e linhas vazias."""
    if not path.exists():
        return []
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        rows: list[dict] = []
        for values in wb[DATA_SHEETS[0]].iter_rows(min_row=2, values_only=True):
            if not any(value is not None and str(value).strip() for value in values):
                continue
            rows.append(
                {column: values[index] if index < len(values) else None for index, column in enumerate(COLUMNS)}
            )
        return rows
    finally:
        wb.close()


def read_existing_keys(path: Path) -> set[str]:
    """Reúne as chaves de dedup já gravadas nas abas de leads."""
    if not path.exists():
        return set()
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        return _existing_keys(wb)
    finally:
        wb.close()


def _row_values(lead: dict, lead_id: str, timestamp: str, key: str) -> list[object]:
    notes = KEY_PATTERN.sub("", _text(_field(lead, "Observações")), count=1).strip() or MISSING
    row: list[object] = []
    for column in COLUMNS:
        if column == "ID":
            row.append(lead_id)
        elif column == "Data da prospecção":
            row.append(timestamp)
        elif column == "Status da prospecção":
            row.append(INITIAL_STATUS)
        elif column == "Data do último contato":
            row.append(None)
        elif column == "Observações":
            row.append(f"key={key}; {notes}")
        else:
            row.append(_field(lead, column))
    return row


def append_leads(path: Path, leads: list[dict], now: datetime | None = None) -> list[str]:
    """Acrescenta leads novos, sem duplicatas nem sobrescrita, e devolve os IDs inseridos."""
    if not path.exists():
        init_workbook(path)
    wb = load_workbook(path)
    inserted: list[str] = []
    try:
        seen = _existing_keys(wb)
        next_number = _next_id_number(wb)
        moment = as_brasilia(now) if now is not None else datetime.now(BRASILIA_TZ)
        timestamp = moment.isoformat(timespec="seconds")
        for lead in leads:
            key = _lead_key(lead)
            if key in seen:
                continue
            seen.add(key)
            lead_id = f"P-{next_number:04d}"
            next_number += 1
            wb[_target_sheet(lead)].append(_row_values(lead, lead_id, timestamp, key))
            inserted.append(lead_id)
        if inserted:
            wb.save(path)
    finally:
        wb.close()
    return inserted


def append_report_summary(path: Path, stats: dict, now: datetime | None = None) -> None:
    """Acrescenta um resumo da execução na aba Relatórios, sem apagar resumos anteriores."""
    if not path.exists():
        init_workbook(path)
    moment = as_brasilia(now) if now is not None else datetime.now(BRASILIA_TZ)
    top = stats.get("top") or []
    values: list[object] = [
        moment.date().isoformat(),
        int(stats.get("pesquisadas", 0) or 0),
        int(stats.get("sem_site", 0) or 0),
        int(stats.get("qualificadas", 0) or 0),
        int(stats.get("descartadas", 0) or 0),
        stats.get("media_pontuacao", 0),
    ]
    for index in range(3):
        item = top[index] if index < len(top) else {}
        values.append(str(item.get("nome") or MISSING) if item else MISSING)
        values.append(int(item.get("pontuacao") or 0) if item else 0)
    wb = load_workbook(path)
    try:
        wb[REPORT_SHEET].append(values)
        wb.save(path)
    finally:
        wb.close()
