import json
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

from src.pipeline import run_pipeline
from src.sheet import read_rows


def test_pipeline_writes_leads_and_report(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    handoff.write_text(
        '{"pesquisadas": 1, "leads": [{"nome": "Barber", "segmento": "barbearia", "cidade": "Canoas", "telefone": "51999991234", "avaliacoes": 60, "nota": 4.7, "site_status": "SEM SITE", "site_confirmado": true, "contatos": ["telefone", "whatsapp", "instagram"], "return_potential": 30, "oportunidade": "perfil ativo sem site próprio"}]}',
        encoding="utf-8",
    )
    wb = tmp_path / "p.xlsx"
    result = run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    assert result["qualificadas"] == 1
    assert (tmp_path / "relatorios" / "2026-11-29.md").exists()
    rows = read_rows(wb)
    assert len(rows) == 1
    assert rows[0]["Status da prospecção"] == "Aguardando aprovação"
    assert rows[0]["Sugestão de site para a empresa"] != "Não encontrado"


def test_pipeline_caps_at_10_qualified(tmp_path: Path):
    leads = []
    for i in range(12):
        leads.append(
            {
                "nome": f"Lead {i}",
                "segmento": "barbearia",
                "cidade": "Canoas",
                "telefone": f"5199999{i:04d}",
                "avaliacoes": 60,
                "nota": 4.7,
                "site_status": "SEM SITE",
                "site_confirmado": True,
                "contatos": ["telefone", "whatsapp", "instagram"],
                "return_potential": 30,
                "oportunidade": "sem site",
            }
        )
    handoff = tmp_path / "handoff.json"
    handoff.write_text(json.dumps({"pesquisadas": 12, "leads": leads}), encoding="utf-8")
    wb = tmp_path / "p.xlsx"
    result = run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    assert result["qualificadas"] == 10
    assert result["descartadas"] == 2
    assert len(read_rows(wb)) == 10


def test_pipeline_sentinel_numeric_defaults(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    handoff.write_text(
        json.dumps(
            {
                "pesquisadas": 1,
                "leads": [
                    {
                        "nome": "Sentinel",
                        "segmento": "barbearia",
                        "cidade": "Canoas",
                        "telefone": "51999991111",
                        "avaliacoes": "Não encontrado",
                        "nota": "Não encontrado",
                        "return_potential": "Não encontrado",
                        "site_status": "SEM SITE",
                        "site_confirmado": True,
                        "contatos": ["telefone"],
                        "oportunidade": "sem site",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    wb = tmp_path / "p.xlsx"
    result = run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    # reviews=0,rating=0 -> rep 0; return_potential default 10; site confirmed 20; direct+rp10 10; direct 5 = 45
    assert result["qualificadas"] == 0
    assert result["descartadas"] == 1
    assert read_rows(wb) == []


def test_pipeline_discards_missing_segment(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    handoff.write_text(
        json.dumps(
            {
                "pesquisadas": 1,
                "leads": [
                    {
                        "nome": "Sem segmento",
                        "segmento": "Não encontrado",
                        "cidade": "Canoas",
                        "telefone": "51999992222",
                        "avaliacoes": 60,
                        "nota": 4.7,
                        "site_status": "SEM SITE",
                        "site_confirmado": True,
                        "contatos": ["telefone", "whatsapp", "instagram"],
                        "return_potential": 30,
                        "oportunidade": "sem site",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    wb = tmp_path / "p.xlsx"
    result = run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    assert result["qualificadas"] == 0
    assert read_rows(wb) == []
