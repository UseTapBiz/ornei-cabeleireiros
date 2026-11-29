"""Pipeline diário de prospecção: handoff -> validação -> pontuação -> planilha -> relatório."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from src.config import HANDOFF, MAX_LEADS, MISSING, REPORT_DIR, WORKBOOK
from src.messages import build_message
from src.report import build_stats, write_report
from src.scoring import classify, is_qualified, score_lead
from src.sheet import append_leads, init_workbook, read_rows
from src.validate import normalize_key, validate_lead


def _safe_int(value: object, default: int) -> int:
    """Converte numéricos do handoff, tratando sentinela como default."""
    if value is None:
        return default
    if isinstance(value, str):
        text = value.strip()
        if not text or text == MISSING:
            return default
        try:
            return int(float(text.replace(",", ".")))
        except ValueError:
            return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_float(value: object, default: float) -> float:
    """Converte numéricos do handoff, tratando sentinela como default."""
    if value is None:
        return default
    if isinstance(value, str):
        text = value.strip()
        if not text or text == MISSING:
            return default
        try:
            return float(text.replace(",", "."))
        except ValueError:
            return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _suggestion(segmento: str, oportunidade: str) -> str:
    """Gera sugestão de site a partir do segmento/oportunidade, sem inventar fatos."""
    seg = str(segmento or "").strip()
    opp = str(oportunidade or "").strip().rstrip(".")
    if opp and opp != MISSING:
        return f"Site profissional para {seg}, com foco em {opp[0].lower() + opp[1:] if len(opp) > 1 else opp.lower()}."
    if seg and seg != MISSING:
        return f"Site profissional para {seg}, com informações claras e contato fácil."
    return MISSING


def _contact_channels(raw: dict, clean: dict) -> list[str]:
    """Usa contatos do handoff quando presentes; senão deriva dos campos normalizados."""
    contatos = raw.get("contatos")
    if isinstance(contatos, list) and contatos:
        channels = [str(c).strip().lower() for c in contatos if str(c).strip()]
        if channels:
            return channels
    channels: list[str] = []
    for field in ("telefone", "whatsapp", "instagram"):
        value = clean.get(field, MISSING)
        if value and value != MISSING:
            channels.append(field)
    return channels


def run_pipeline(handoff: Path, workbook: Path, report_dir: Path, now: datetime) -> dict:
    """Executa o pipeline diário e devolve o dict de stats."""
    init_workbook(workbook)

    payload = json.loads(handoff.read_text(encoding="utf-8"))
    pesquisadas = int(payload.get("pesquisadas", 0) or 0)
    raw_leads = payload.get("leads") or []

    existing_keys = {
        normalize_key(
            str(row.get("Nome da empresa") or MISSING),
            str(row.get("Telefone") or MISSING),
            str(row.get("Cidade") or MISSING),
        )
        for row in read_rows(workbook)
    }

    sem_site_total = 0
    qualified: list[dict] = []
    for raw in raw_leads:
        if not isinstance(raw, dict):
            continue
        clean, errors = validate_lead(raw)
        if errors:
            continue

        segmento = str(clean.get("segmento") or MISSING).strip()
        if not segmento or segmento == MISSING:
            continue

        site_status = str(clean.get("site_status") or MISSING).strip() or MISSING
        if site_status.upper() == "SEM SITE":
            sem_site_total += 1

        site_confirmado = bool(raw.get("site_confirmado", False))
        reviews = _safe_int(raw.get("avaliacoes", 0), 0)
        rating = _safe_float(raw.get("nota", 0.0), 0.0)
        return_potential = _safe_int(raw.get("return_potential", 10), 10)
        contatos = _contact_channels(raw, clean)

        evidence = {
            "return_potential": return_potential,
            "reviews": reviews,
            "rating": rating,
            "site_absence_confirmed": site_confirmado,
            "contact_channels": contatos,
            "has_instagram": "instagram" in contatos,
        }
        score, notes = score_lead(evidence)
        if not is_qualified(site_status, score):
            continue

        oportunidade = str(clean.get("oportunidade") or MISSING).strip() or MISSING
        key = normalize_key(
            str(clean.get("nome") or MISSING),
            str(clean.get("telefone") or MISSING),
            str(clean.get("cidade") or MISSING),
        )
        if key in existing_keys:
            continue
        existing_keys.add(key)

        message = build_message(str(clean.get("nome")), segmento, oportunidade)

        lead_row = {
            "nome": clean.get("nome", MISSING),
            "segmento": segmento,
            "cidade": clean.get("cidade", MISSING),
            "bairro": clean.get("bairro", MISSING),
            "endereco": clean.get("endereco", MISSING),
            "telefone": clean.get("telefone", MISSING),
            "whatsapp": clean.get("whatsapp", MISSING),
            "instagram": clean.get("instagram", MISSING),
            "facebook": clean.get("facebook", MISSING),
            "maps_url": clean.get("maps_url", MISSING),
            "site_proprio": clean.get("site_proprio", MISSING),
            "site_status": site_status,
            "nota": rating if rating else clean.get("nota", MISSING),
            "avaliacoes": reviews if reviews else clean.get("avaliacoes", MISSING),
            "oportunidade": oportunidade,
            "sugestao_site": _suggestion(segmento, oportunidade),
            "pontuacao": score,
            "classificacao": classify(score),
            "mensagem": message,
            "justificativas": notes,
        }
        qualified.append(lead_row)

    qualified.sort(key=lambda row: int(row.get("pontuacao") or 0), reverse=True)
    qualified = qualified[:MAX_LEADS]

    append_leads(workbook, qualified)

    # Build stats from the rows actually written to the main sheet for this run.
    # read_rows returns all rows; filter to those inserted by matching names/keys is complex,
    # but qualified list already represents inserted set (append_leads dedups). For stats,
    # we should report on qualified leads inserted now. Use qualified mapped to column names.
    stat_rows = []
    for lead in qualified:
        stat_rows.append(
            {
                "Nome da empresa": lead.get("nome", MISSING),
                "Segmento": lead.get("segmento", MISSING),
                "Cidade": lead.get("cidade", MISSING),
                "Situação do site": lead.get("site_status", MISSING),
                "Pontuação comercial": int(lead.get("pontuacao") or 0),
                "Observações": " ".join(lead.get("justificativas") or []),
            }
        )

    stats = build_stats(pesquisadas, stat_rows)
    # sem_site no relatório conta leads SEM SITE identificados no handoff (antes do corte/cap).
    stats["sem_site"] = sem_site_total
    stats["descartadas"] = max(0, pesquisadas - stats["qualificadas"])
    report_path = report_dir / f"{now:%Y-%m-%d}.md"
    write_report(report_path, stats, stats["top"])
    return stats


if __name__ == "__main__":
    result = run_pipeline(HANDOFF, WORKBOOK, REPORT_DIR, datetime.now())
    print(json.dumps(result, ensure_ascii=False, indent=2))
