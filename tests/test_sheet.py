from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import load_workbook

from src.config import COLUMNS, INITIAL_STATUS, MISSING
from src.sheet import append_leads, append_report_summary, init_workbook, read_rows
from src.validate import normalize_key

BRASILIA = ZoneInfo("America/Sao_Paulo")


def test_init_workbook_creates_tabs_headers_freeze_and_filter(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    wb = load_workbook(path)
    assert wb.sheetnames == ["Prospecção", "Secundários", "Relatórios"]
    ws = wb["Prospecção"]
    assert [c.value for c in ws[1]] == list(COLUMNS)
    assert ws.freeze_panes == "A2"
    assert ws.auto_filter.ref == f"A1:X1"
    assert [c.value for c in wb["Relatórios"][1]] == [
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
    ]


def test_append_leads_skips_existing_keys(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    lead = {"nome": "Barber", "cidade": "Canoas", "telefone": "(51) 99999-1234"}
    ids1 = append_leads(path, [lead])
    ids2 = append_leads(path, [dict(lead)])
    assert len(ids1) == 1
    assert ids2 == []
    rows = read_rows(path)
    assert len(rows) == 1
    assert rows[0]["Status da prospecção"] == INITIAL_STATUS


def test_append_leads_routes_non_sem_site_to_secundarios(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    ids = append_leads(
        path,
        [
            {
                "nome": "Com site",
                "cidade": "Canoas",
                "telefone": "(51) 99999-1234",
                "site_status": "SITE FUNCIONAL",
            },
            {
                "nome": "Sem site",
                "cidade": "Canoas",
                "telefone": "(51) 99999-2222",
                "site_status": "SEM SITE",
            },
        ],
    )
    assert ids == ["P-0001", "P-0002"]
    assert [row["Nome da empresa"] for row in read_rows(path)] == ["Sem site"]
    wb = load_workbook(path)
    secondary = wb["Secundários"]
    assert [c.value for c in secondary[1]] == list(COLUMNS)
    assert [secondary.cell(row=2, column=3).value] == ["Com site"]


def test_append_leads_writes_iso_timestamp_status_and_missing_values(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    lead = {"nome": "Barber", "cidade": "Canoas", "telefone": "(51) 99999-1234"}
    assert append_leads(path, [lead]) == ["P-0001"]
    row = read_rows(path)[0]
    assert row["ID"] == "P-0001"
    assert datetime.fromisoformat(row["Data da prospecção"])
    assert row["Status da prospecção"] == INITIAL_STATUS
    assert row["Data do último contato"] is None
    assert row["Segmento"] == MISSING
    expected_key = normalize_key("Barber", "(51) 99999-1234", "Canoas")
    assert row["Observações"] == f"key={expected_key}; {MISSING}"


def test_append_leads_accepts_column_names_and_justificativas(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    lead = {
        "Nome da empresa": "Barber",
        "Cidade": "Canoas",
        "Telefone": "(51) 99999-1234",
        "Site próprio": "https://exemplo.teste",
        "Situação do site": "SEM SITE",
        "Pontuação comercial": 85,
        "Classificação da oportunidade": "excelente",
        "Mensagem personalizada": "Olá, Barber!",
        "justificativas": ["Retorno 30 pontos.", "Reputação 20 pontos."],
    }
    append_leads(path, [lead])
    row = read_rows(path)[0]
    assert row["Site próprio"] == "https://exemplo.teste"
    assert row["Situação do site"] == "SEM SITE"
    assert row["Pontuação comercial"] == 85
    assert row["Classificação da oportunidade"] == "excelente"
    assert row["Mensagem personalizada"] == "Olá, Barber!"
    assert row["Observações"].endswith("Retorno 30 pontos. Reputação 20 pontos.")


def test_append_leads_skips_duplicates_within_batch(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    lead = {"nome": "Barber", "cidade": "Canoas", "telefone": "(51) 99999-1234"}
    assert append_leads(path, [lead, dict(lead)]) == ["P-0001"]
    assert len(read_rows(path)) == 1


def test_init_workbook_is_idempotent_and_preserves_rows(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    append_leads(path, [{"nome": "Barber", "cidade": "Canoas", "telefone": "(51) 99999-1234"}])
    wb = load_workbook(path)
    status_column = COLUMNS.index("Status da prospecção") + 1
    wb["Prospecção"].cell(row=2, column=status_column, value="Contatado")
    wb.save(path)
    wb.close()

    init_workbook(path)
    rows = read_rows(path)
    assert len(rows) == 1
    assert rows[0]["Status da prospecção"] == "Contatado"


def test_append_leads_uses_injected_timestamp(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    now = datetime(2026, 11, 29, 8, 0, tzinfo=BRASILIA)
    assert append_leads(path, [{"nome": "Barber", "cidade": "Canoas"}], now=now) == ["P-0001"]
    assert read_rows(path)[0]["Data da prospecção"] == "2026-11-29T08:00:00-03:00"


def test_append_report_summary_is_append_only(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    stats = {
        "pesquisadas": 12,
        "sem_site": 4,
        "qualificadas": 3,
        "descartadas": 9,
        "media_pontuacao": 77,
        "top": [
            {"nome": "A", "pontuacao": 90},
            {"nome": "B", "pontuacao": 70},
            {"nome": "C", "pontuacao": 60},
        ],
    }
    append_report_summary(path, stats, datetime(2026, 11, 29, 8, 0, tzinfo=BRASILIA))
    append_report_summary(path, stats, datetime(2026, 11, 30, 8, 0, tzinfo=BRASILIA))

    wb = load_workbook(path)
    rows = [row for row in wb["Relatórios"].iter_rows(min_row=2, values_only=True) if row[0]]
    assert len(rows) == 2
    assert rows[0][:6] == ("2026-11-29", 12, 4, 3, 9, 77)
    assert rows[0][6:] == ("A", 90, "B", 70, "C", 60)
    assert rows[1][0] == "2026-11-30"
    wb.close()


def test_read_rows_skips_blank_rows(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    wb = load_workbook(path)
    wb["Prospecção"].append([None] * len(COLUMNS))
    wb.save(path)
    wb.close()

    append_leads(path, [{"nome": "Barber", "cidade": "Canoas", "telefone": "(51) 99999-1234"}])
    rows = read_rows(path)
    assert len(rows) == 1
    assert rows[0]["Nome da empresa"] == "Barber"
