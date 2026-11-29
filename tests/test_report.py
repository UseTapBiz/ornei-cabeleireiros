from pathlib import Path

from src.report import build_stats, write_report


def test_build_stats_counts_and_average():
    rows = [
        {"Segmento": "barbearia", "Cidade": "Canoas", "Pontuação comercial": 90},
        {"Segmento": "dentista", "Cidade": "Porto Alegre", "Pontuação comercial": 70},
    ]
    stats = build_stats(5, rows)
    assert stats["pesquisadas"] == 5
    assert stats["sem_site"] == 2
    assert stats["qualificadas"] == 2
    assert stats["descartadas"] == 3
    assert stats["media_pontuacao"] == 80
    assert stats["segmentos"] == ["barbearia", "dentista"]
    assert stats["cidades"] == ["Canoas", "Porto Alegre"]


def test_build_stats_top_three_with_reason():
    rows = [
        {
            "Nome da empresa": "A",
            "Segmento": "barbearia",
            "Cidade": "Canoas",
            "Pontuação comercial": 70,
            "Observações": "key=x; motivo A",
        },
        {
            "Nome da empresa": "B",
            "Segmento": "dentista",
            "Cidade": "Canoas",
            "Pontuação comercial": 95,
            "Observações": "key=x; motivo B",
        },
        {
            "Nome da empresa": "C",
            "Segmento": "pet shop",
            "Cidade": "Esteio",
            "Pontuação comercial": 80,
            "Observações": "key=x; motivo C",
        },
        {
            "Nome da empresa": "D",
            "Segmento": "academia",
            "Cidade": "Canoas",
            "Pontuação comercial": 60,
            "Observações": "key=x; motivo D",
        },
    ]
    stats = build_stats(10, rows)
    assert [item["nome"] for item in stats["top"]] == ["B", "C", "A"]
    assert stats["top"][0]["pontuacao"] == 95
    assert "motivo B" in stats["top"][0]["motivo"]


def test_write_report_contains_required_fields(tmp_path: Path):
    stats = {
        "pesquisadas": 12,
        "sem_site": 4,
        "qualificadas": 3,
        "descartadas": 9,
        "segmentos": ["barbearia", "dentista"],
        "cidades": ["Canoas"],
        "media_pontuacao": 77.5,
        "top": [
            {"nome": "Barber", "pontuacao": 90, "motivo": "Sem site confirmado"},
        ],
    }
    path = tmp_path / "2026-11-29.md"
    write_report(path, stats, stats["top"])
    content = path.read_text(encoding="utf-8")
    for text in [
        "12",
        "4",
        "3",
        "9",
        "barbearia",
        "Canoas",
        "77.5",
        "Barber",
        "90",
        "Sem site confirmado",
    ]:
        assert text in content
