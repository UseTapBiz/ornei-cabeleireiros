import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import load_workbook

from src.pipeline import run_pipeline
from src.sheet import read_rows

BRASILIA = ZoneInfo("America/Sao_Paulo")


def _write_handoff(path: Path, leads: list[dict], pesquisadas: int | None = None) -> None:
    count = len(leads) if pesquisadas is None else pesquisadas
    path.write_text(json.dumps({"pesquisadas": count, "leads": leads}), encoding="utf-8")


def _lead(name: str, phone: str, **overrides: object) -> dict:
    lead = {
        "nome": name,
        "segmento": "barbearia",
        "cidade": "Canoas",
        "telefone": phone,
        "avaliacoes": 60,
        "nota": 4.7,
        "site_status": "SEM SITE",
        "site_confirmado": True,
        "contatos": ["telefone"],
        "return_potential": 30,
        "oportunidade": "perfil ativo sem site próprio",
    }
    lead.update(overrides)
    return lead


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
    # 30 retorno + 20 reputação + 20 ausência + 20 captação + 5 contato = 95.
    assert rows[0]["Pontuação comercial"] == 95
    assert "Contato direto (telefone)" in rows[0]["Observações"]
    assert "instagram verificados" not in rows[0]["Observações"]


def test_declared_contacts_without_verified_fields_cannot_raise_score(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    _write_handoff(
        handoff,
        [
            _lead("Honesto", "(51) 99999-1234", contatos=["telefone"]),
            _lead(
                "Declarado",
                "(51) 99999-5678",
                contatos=["telefone", "whatsapp", "instagram"],
            ),
        ],
    )
    wb = tmp_path / "p.xlsx"
    run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    rows = {row["Nome da empresa"]: row for row in read_rows(wb)}
    assert rows["Honesto"]["Pontuação comercial"] == 95
    assert rows["Declarado"]["Pontuação comercial"] == 95
    assert "whatsapp" not in rows["Declarado"]["Observações"]
    assert "instagram" not in rows["Declarado"]["Observações"]


def test_pipeline_caps_at_10_qualified(tmp_path: Path):
    leads = []
    for i in range(12):
        leads.append(
            _lead(
                f"Lead {i}",
                f"5199999{i:04d}",
                contatos=["telefone", "whatsapp", "instagram"],
            )
        )
    handoff = tmp_path / "handoff.json"
    _write_handoff(handoff, leads)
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
    # Sem retorno informado: 0 pontos. Total 0 rep + 20 ausência + 0 captação + 5 contato = 25.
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


def test_pipeline_routes_known_non_sem_site_leads_to_secondary_and_ignores_them_in_stats(
    tmp_path: Path,
):
    handoff = tmp_path / "handoff.json"
    _write_handoff(
        handoff,
        [
            _lead("Sem Site", "(51) 99999-0001"),
            _lead("Com Site", "(51) 99999-0002", site_status="SITE FUNCIONAL", site_confirmado=False),
            _lead("Desatualizado", "(51) 99999-0003", site_status="SITE DESATUALIZADO", site_confirmado=False),
            _lead("Indisponível", "(51) 99999-0004", site_status="SITE INDISPONÍVEL", site_confirmado=False),
            _lead("Situação incerta", "(51) 99999-0005", site_status="Não encontrado", site_confirmado=False),
        ],
    )
    wb = tmp_path / "p.xlsx"
    stats = run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    book = load_workbook(wb)
    secondary = [row[2] for row in book["Secundários"].iter_rows(min_row=2, values_only=True) if row[2]]
    assert [row["Nome da empresa"] for row in read_rows(wb)] == ["Sem Site"]
    assert secondary == ["Com Site", "Desatualizado", "Indisponível"]
    assert stats["qualificadas"] == 1
    assert stats["sem_site"] == 1
    assert stats["descartadas"] == 4
    assert stats["media_pontuacao"] == 95
    assert [item["nome"] for item in stats["top"]] == ["Sem Site"]
    book.close()


def test_pipeline_second_run_is_noop_for_cap_report_and_summary(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    leads = [
        _lead(
            "Corte Urbano" if i == 10 else f"Lead {i}",
            f"5199999{i:04d}",
            avaliacoes=31,
            nota=5.0,
        )
        for i in range(11)
    ]
    _write_handoff(handoff, leads)
    wb = tmp_path / "p.xlsx"
    reports = tmp_path / "relatorios"
    now = datetime(2026, 11, 29, 8, 0, tzinfo=BRASILIA)

    first = run_pipeline(handoff, wb, reports, now)
    assert first["qualificadas"] == 10
    assert len(read_rows(wb)) == 10
    report = reports / "2026-11-29.md"
    report_bytes = report.read_bytes()
    book = load_workbook(wb)
    summary_before = sum(1 for row in book["Relatórios"].iter_rows(min_row=2, values_only=True) if row[0])
    book.close()

    second = run_pipeline(handoff, wb, reports, now)
    assert second["qualificadas"] == 0
    assert len(read_rows(wb)) == 10
    assert all(row["Nome da empresa"] != "Corte Urbano" for row in read_rows(wb))
    assert report.read_bytes() == report_bytes
    book = load_workbook(wb)
    summary_after = sum(1 for row in book["Relatórios"].iter_rows(min_row=2, values_only=True) if row[0])
    book.close()
    assert summary_after == summary_before == 1


def test_pipeline_cap_counts_only_rows_inserted_today_in_brasilia(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    _write_handoff(handoff, [_lead(f"Ontem {i}", f"5198888{i:04d}") for i in range(5)])
    wb = tmp_path / "p.xlsx"
    reports = tmp_path / "relatorios"
    # 02:00 UTC em 29/11 ainda é 28/11 em Brasília.
    run_pipeline(handoff, wb, reports, datetime(2026, 11, 29, 2, 0, tzinfo=timezone.utc))
    assert len(read_rows(wb)) == 5
    assert (reports / "2026-11-28.md").exists()

    _write_handoff(handoff, [_lead(f"Hoje {i}", f"5197777{i:04d}") for i in range(10)])
    result = run_pipeline(handoff, wb, reports, datetime(2026, 11, 29, 8, 0, tzinfo=BRASILIA))
    assert result["qualificadas"] == 10
    assert len(read_rows(wb)) == 15
    assert (reports / "2026-11-29.md").exists()


def test_pipeline_writes_timezone_aware_timestamp_from_injected_now(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    _write_handoff(handoff, [_lead("Barber", "(51) 99999-1234")])
    wb = tmp_path / "p.xlsx"
    run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0, tzinfo=BRASILIA))
    timestamp = read_rows(wb)[0]["Data da prospecção"]
    assert timestamp == "2026-11-29T08:00:00-03:00"
    assert datetime.fromisoformat(timestamp).utcoffset() == timedelta(hours=-3)


def test_pipeline_derives_factual_opportunity_instead_of_sentinel(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    _write_handoff(
        handoff,
        [_lead("Barber", "(51) 99999-1234", oportunidade="Não encontrado", site_confirmado="sim")],
    )
    wb = tmp_path / "p.xlsx"
    run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    row = read_rows(wb)[0]
    assert row["Principal oportunidade identificada"] == "perfil público ativo sem site próprio divulgado"
    assert "Não encontrado" not in row["Mensagem personalizada"]
    assert "Ausência de site confirmada: 20 pontos." in row["Observações"]
    assert row["Pontuação comercial"] == 95


def test_pipeline_site_confirmado_string_false_does_not_award_absence_points(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    _write_handoff(
        handoff,
        [
            _lead("Confirmado", "(51) 99999-1234", site_confirmado="true"),
            _lead("Negado", "(51) 99999-5678", site_confirmado="false"),
            _lead("Nao", "(51) 99999-9012", site_confirmado="não"),
        ],
    )
    wb = tmp_path / "p.xlsx"
    run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    rows = {row["Nome da empresa"]: row for row in read_rows(wb)}
    assert rows["Confirmado"]["Pontuação comercial"] == 95
    assert rows["Negado"]["Pontuação comercial"] == 75
    assert rows["Nao"]["Pontuação comercial"] == 75
    assert "Ausência de site não confirmada: 0 pontos." in rows["Negado"]["Observações"]


def test_literal_pipeline_command_runs_from_project_root(tmp_path: Path):
    source = Path(__file__).resolve().parents[1]
    root = tmp_path / "project"
    shutil.copytree(source / "src", root / "src", ignore=shutil.ignore_patterns("__pycache__"))
    (root / "data").mkdir(parents=True)
    _write_handoff(root / "data" / "handoff.json", [_lead("Barber", "(51) 99999-1234")])

    result = subprocess.run(
        [sys.executable, "src/pipeline.py"],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["qualificadas"] == 1
    assert len(read_rows(root / "prospeccao.xlsx")) == 1

    as_module = subprocess.run(
        [sys.executable, "-m", "src.pipeline"],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert as_module.returncode == 0, as_module.stderr
    assert json.loads(as_module.stdout)["qualificadas"] == 0


def test_pipeline_routes_functional_domain_to_secondary(tmp_path: Path):
    lead = _lead("Com Domínio", "(51) 99999-1234")
    lead["site_checks"] = {
        "maps_site_url": "https://www.instagram.com/salao/",
        "instagram_bio_url": "Não encontrado",
        "public_search": "Instagram e diretórios",
        "candidate_domains": [{"domain": "salao.com.br", "dns": "resolve", "http": "functional"}],
    }
    _write_handoff(tmp_path / "h.json", [lead])
    wb = tmp_path / "p.xlsx"
    stats = run_pipeline(tmp_path / "h.json", wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    assert stats["qualificadas"] == 0
    assert stats["sem_site"] == 0
    assert read_rows(wb) == []
    book = load_workbook(wb)
    secondary = [row[2] for row in book["Secundários"].iter_rows(min_row=2, values_only=True) if row[2]]
    book.close()
    assert secondary == ["Com Domínio"]


def test_pipeline_records_check_notes_in_observations(tmp_path: Path):
    lead = _lead("Sem Site", "(51) 99999-1234")
    lead["site_checks"] = {
        "maps_site_url": "https://www.instagram.com/salao/",
        "instagram_bio_url": "https://wa.me/5551999999999",
        "public_search": "Facebook e diretórios",
        "candidate_domains": [{"domain": "salao.com.br", "dns": "nxdomain", "http": "not_tested"}],
    }
    _write_handoff(tmp_path / "h.json", [lead])
    wb = tmp_path / "p.xlsx"
    run_pipeline(tmp_path / "h.json", wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    assert "instagram" in read_rows(wb)[0]["Observações"].lower()
    assert "sem dns" in read_rows(wb)[0]["Observações"].lower()
