"""Pipeline diário de prospecção: handoff -> validação -> pontuação -> planilha -> relatório."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

# Permite tanto `python src/pipeline.py` (arquivo executado como script, sem
# pacote) quanto `python -m src.pipeline`: o segundo já tem a raiz no sys.path.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import (  # noqa: E402
    BRASILIA_TZ,
    HANDOFF,
    MAX_LEADS,
    MISSING,
    REPORT_DIR,
    WORKBOOK,
    as_brasilia,
)
from src.messages import build_message  # noqa: E402
from src.report import build_stats, write_report  # noqa: E402
from src.scoring import classify, is_qualified, score_lead  # noqa: E402
from src.sheet import (  # noqa: E402
    append_leads,
    append_report_summary,
    init_workbook,
    read_existing_keys,
    read_rows,
)
from src.validate import normalize_key, validate_lead  # noqa: E402

SECONDARY_STATUSES: frozenset[str] = frozenset(
    {"SITE INDISPONÍVEL", "SITE DESATUALIZADO", "SITE FUNCIONAL"}
)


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


def _as_bool(value: object) -> bool:
    """Interpreta booleanos explícitos e as strings positivas/negativas do handoff."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value == 1
    text = str(value or "").strip().lower()
    if text in {"true", "1", "sim", "s", "yes"}:
        return True
    if text in {"false", "0", "não", "nao", "n", "no"}:
        return False
    return False


def _suggestion(segmento: str, oportunidade: str) -> str:
    """Gera sugestão de site a partir do segmento/oportunidade, sem inventar fatos."""
    seg = str(segmento or "").strip()
    opp = str(oportunidade or "").strip().rstrip(".")
    if opp and opp != MISSING:
        return f"Site profissional para {seg}, com foco em {opp[0].lower() + opp[1:] if len(opp) > 1 else opp.lower()}."
    if seg and seg != MISSING:
        return f"Site profissional para {seg}, com informações claras e contato fácil."
    return MISSING


def _contact_channels(clean: dict) -> list[str]:
    """Só considera canais com valor verificável nos campos normalizados do lead."""
    channels: list[str] = []
    for field in ("telefone", "whatsapp", "instagram"):
        value = clean.get(field, MISSING)
        if value and value != MISSING:
            channels.append(field)
    return channels


def _observed_opportunity(clean: dict, site_status: str, site_confirmado: bool) -> str:
    """Usa a oportunidade informada ou um fato observado; nunca grava o sentinela."""
    value = str(clean.get("oportunidade") or "").strip()
    if value and value != MISSING:
        return value
    if site_status.strip().upper() == "SEM SITE" and site_confirmado:
        return "perfil público ativo sem site próprio divulgado"
    reviews = str(clean.get("avaliacoes") or MISSING)
    if reviews and reviews != MISSING:
        return f"perfil público com {reviews} avaliações no Maps"
    site = str(clean.get("site_proprio") or MISSING)
    if site and site != MISSING:
        return "site próprio divulgado no perfil"
    return ""


def _count_today_main_rows(workbook: Path, day: datetime.date) -> int:
    """Conta linhas principais inseridas no dia, em America/Sao_Paulo."""
    count = 0
    for row in read_rows(workbook):
        try:
            timestamp = datetime.fromisoformat(str(row.get("Data da prospecção") or ""))
        except ValueError:
            continue
        if as_brasilia(timestamp).date() == day:
            count += 1
    return count


def run_pipeline(handoff: Path, workbook: Path, report_dir: Path, now: datetime) -> dict:
    """Executa o pipeline diário e devolve o dict de stats."""
    moment = as_brasilia(now)
    init_workbook(workbook)

    payload = json.loads(handoff.read_text(encoding="utf-8"))
    pesquisadas = int(payload.get("pesquisadas", 0) or 0)
    raw_leads = payload.get("leads") or []

    existing_keys = read_existing_keys(workbook)
    remaining = max(0, MAX_LEADS - _count_today_main_rows(workbook, moment.date()))

    sem_site_total = 0
    qualified: list[dict] = []
    secondary: list[dict] = []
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
        site_confirmado = _as_bool(raw.get("site_confirmado", False))
        reviews = _safe_int(raw.get("avaliacoes", 0), 0)
        rating = _safe_float(raw.get("nota", 0.0), 0.0)
        return_potential = _safe_int(raw.get("return_potential", 0), 0)
        contatos = _contact_channels(clean)

        evidence = {
            "return_potential": return_potential,
            "reviews": reviews,
            "rating": rating,
            "site_absence_confirmed": site_confirmado,
            "contact_channels": contatos,
            "has_instagram": "instagram" in contatos,
        }
        score, notes = score_lead(evidence)

        key = normalize_key(
            str(clean.get("nome") or MISSING),
            str(clean.get("telefone") or MISSING),
            str(clean.get("cidade") or MISSING),
        )
        if key in existing_keys:
            continue
        existing_keys.add(key)
        if site_status.upper() == "SEM SITE":
            sem_site_total += 1

        oportunidade = _observed_opportunity(clean, site_status, site_confirmado)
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
            "mensagem": build_message(str(clean.get("nome")), segmento, oportunidade),
            "justificativas": notes,
        }
        if is_qualified(site_status, score):
            qualified.append(lead_row)
        elif site_status.upper() in SECONDARY_STATUSES:
            secondary.append(lead_row)

    qualified.sort(key=lambda row: int(row.get("pontuacao") or 0), reverse=True)
    qualified = qualified[:remaining]

    main_ids = append_leads(workbook, qualified, now=moment)
    secondary_ids = append_leads(workbook, secondary, now=moment)

    # Stats e top vêm somente das linhas principais efetivamente inseridas agora.
    inserted_ids = set(main_ids)
    inserted_rows = [row for row in read_rows(workbook) if row.get("ID") in inserted_ids] if inserted_ids else []
    stats = build_stats(pesquisadas, inserted_rows)
    stats["sem_site"] = sem_site_total
    stats["descartadas"] = max(0, pesquisadas - stats["qualificadas"])

    report_path = report_dir / f"{moment:%Y-%m-%d}.md"
    report_existed = report_path.exists()
    if main_ids or not report_existed:
        write_report(report_path, stats, stats["top"])
    # Rerun sem nada novo não acrescenta resumo duplicado nem reescreve o relatório.
    if main_ids or secondary_ids or not report_existed:
        append_report_summary(workbook, stats, moment)
    return stats


if __name__ == "__main__":
    result = run_pipeline(HANDOFF, WORKBOOK, REPORT_DIR, datetime.now(BRASILIA_TZ))
    print(json.dumps(result, ensure_ascii=False, indent=2))
