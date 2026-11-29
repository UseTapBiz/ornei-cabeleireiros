"""Decisão determinística sobre as evidências de site coletadas no navegador.

O módulo não faz rede: o agente registra no handoff o que observou e aqui a
evidência é transformada em classificação. Isso mantém a rotina diária sem
dependências externas e permite testar os falsos positivos que levaram a
Avenza a ser classificada como `SEM SITE`.
"""

from __future__ import annotations

from urllib.parse import urlparse

from src.config import MISSING

SOCIAL_HOSTS: frozenset[str] = frozenset(
    {
        "instagram.com",
        "facebook.com",
        "wa.me",
        "whatsapp.com",
        "linktr.ee",
        "beacons.ai",
        "maptons.com",
        "nainter.net",
    }
)

_TRUE_VALUES = frozenset({"true", "1", "sim", "yes"})


def _as_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE_VALUES


def _host(value: object) -> str | None:
    """Extrai o host de uma URL completa ou de um endereço sem esquema."""
    text = str(value or "").strip()
    if not text or text == MISSING:
        return None
    if "://" not in text:
        text = f"http://{text}"
    host = (urlparse(text).hostname or "").lower()
    host = host[4:] if host.startswith("www.") else host
    return host or None


def _own_domains(raw: dict, checks: dict) -> list[str]:
    """Domínios próprios apontados pelo Maps ou pela bio, na ordem observada."""
    domains: list[str] = []
    for key in ("maps_site_url", "instagram_bio_url"):
        for source in (raw, checks):
            host = _host(source.get(key))
            if host and host not in SOCIAL_HOSTS and host not in domains:
                domains.append(host)
    return domains


def evaluate_site_checks(raw: dict) -> tuple[bool, str, list[str]]:
    """Devolve `(site_confirmado, site_status, notas)` para um lead do handoff.

    Handoffs sem `site_checks` mantêm exatamente o comportamento anterior.
    """
    status = str(raw.get("site_status") or MISSING).strip() or MISSING
    confirmed = _as_bool(raw.get("site_confirmado", False))
    checks = raw.get("site_checks")
    if not isinstance(checks, dict):
        return confirmed, status, []

    notes: list[str] = []
    unavailable: str | None = None

    for value in (checks.get("maps_site_url"), checks.get("instagram_bio_url")):
        host = _host(value)
        if host in SOCIAL_HOSTS:
            notes.append(f"Link {host} não é site próprio.")

    for domain in _own_domains(raw, checks):
        notes.append(f"Domínio próprio {domain} apontado como site.")
        return False, "SITE FUNCIONAL", notes

    candidates = checks.get("candidate_domains")
    for candidate in candidates if isinstance(candidates, list) else []:
        if not isinstance(candidate, dict):
            continue
        domain = str(candidate.get("domain") or "").strip()
        if not domain:
            continue
        domain = domain[4:] if domain.lower().startswith("www.") else domain
        dns = str(candidate.get("dns") or "").strip().lower()
        http = str(candidate.get("http") or "").strip().lower()

        if dns == "nxdomain":
            notes.append(f"Domínio {domain} sem DNS, descartado.")
            continue
        if http == "failed":
            unavailable = unavailable or domain
            continue
        notes.append(f"Domínio {domain} responde como site próprio.")
        return False, "SITE FUNCIONAL", notes

    if unavailable:
        notes.append(f"Domínio {unavailable} falhou nas duas tentativas.")
        return False, "SITE INDISPONÍVEL", notes

    return confirmed, status, notes
