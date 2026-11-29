"""Relatório diário da prospecção."""

from __future__ import annotations

from pathlib import Path

from src.config import MISSING


def _reason(row: dict) -> str:
    """Extrai o motivo humano das observações gravadas na planilha."""
    notes = str(row.get("Observações") or "").strip()
    if not notes:
        return MISSING
    # Observações são gravadas como "key=...; motivo1. motivo2."
    if "; " in notes:
        notes = notes.split("; ", 1)[1].strip()
    return notes or MISSING


def build_stats(pesquisadas: int, rows: list[dict]) -> dict:
    """Calcula os contadores e o top 3 exigidos pelo relatório diário."""
    qualificadas = len(rows)
    scores = [int(row.get("Pontuação comercial") or 0) for row in rows]
    media = round(sum(scores) / qualificadas) if qualificadas else 0
    sem_site = sum(
        1 for row in rows if str(row.get("Situação do site") or "").strip().upper() == "SEM SITE"
    )
    if not sem_site and rows and "Situação do site" not in rows[0]:
        sem_site = qualificadas

    segmentos: list[str] = []
    cidades: list[str] = []
    for row in rows:
        segmento = str(row.get("Segmento") or MISSING).strip() or MISSING
        cidade = str(row.get("Cidade") or MISSING).strip() or MISSING
        if segmento not in segmentos:
            segmentos.append(segmento)
        if cidade not in cidades:
            cidades.append(cidade)

    ranked = sorted(rows, key=lambda row: int(row.get("Pontuação comercial") or 0), reverse=True)
    top = [
        {
            "nome": str(row.get("Nome da empresa") or MISSING),
            "pontuacao": int(row.get("Pontuação comercial") or 0),
            "motivo": _reason(row),
        }
        for row in ranked[:3]
    ]

    return {
        "pesquisadas": pesquisadas,
        "sem_site": sem_site,
        "qualificadas": qualificadas,
        "descartadas": max(0, pesquisadas - qualificadas),
        "segmentos": segmentos,
        "cidades": cidades,
        "media_pontuacao": media,
        "top": top,
    }


def write_report(path: Path, stats: dict, top: list[dict]) -> None:
    """Escreve o relatório diário em Markdown com todos os campos exigidos."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Relatório diário de prospecção",
        "",
        f"- Pesquisadas: {stats.get('pesquisadas', 0)}",
        f"- Sem site: {stats.get('sem_site', 0)}",
        f"- Qualificadas: {stats.get('qualificadas', 0)}",
        f"- Descartadas: {stats.get('descartadas', 0)}",
        f"- Média de pontuação: {stats.get('media_pontuacao', 0)}",
        f"- Segmentos: {', '.join(stats.get('segmentos', [])) or MISSING}",
        f"- Cidades: {', '.join(stats.get('cidades', [])) or MISSING}",
        "",
        "## 3 melhores oportunidades",
        "",
    ]
    if not top:
        lines.append("- Nenhuma oportunidade qualificada.")
    else:
        for item in top:
            nome = item.get("nome", MISSING)
            pontuacao = item.get("pontuacao", 0)
            motivo = item.get("motivo", MISSING)
            lines.append(f"- {nome} ({pontuacao} pontos): {motivo}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
