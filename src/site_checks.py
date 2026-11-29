"""Decisão determinística sobre as evidências de site coletadas no navegador.

O módulo não faz rede: o agente registra no handoff o que observou e aqui a
evidência é transformada em classificação. Isso mantém a rotina diária sem
dependências externas e permite testar os falsos positivos que levaram a
Avenza a ser classificada como `SEM SITE`.
"""

from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlparse

from src.config import MISSING

# Sufixos, não hosts exatos: m.facebook.com e l.instagram.com também são externos.
SOCIAL_HOSTS: frozenset[str] = frozenset(
    {
        "instagram.com",
        "facebook.com",
        "fb.com",
        "wa.me",
        "whatsapp.com",
        "linktr.ee",
        "beacons.ai",
        "maptons.com",
        "nainter.net",
        "tiktok.com",
        "twitter.com",
        "x.com",
        "youtube.com",
        "youtu.be",
        "pinterest.com",
        "linkedin.com",
        "threads.net",
        "telegram.me",
        "t.me",
        "bit.ly",
        "tinyurl.com",
        "t.co",
        "goo.gl",
        "is.gd",
        "ow.ly",
        "buff.ly",
        "rebrand.ly",
        "cutt.ly",
        "s.id",
        "google.com",
        "g.co",
    }
)

# Evidência manual verificada fora do handoff: domínio próprio responde HTTP 200.
# Identifica o lead por nome + telefone para não atingir negócio com nome parecido.
KNOWN_OWN_SITES = (
    {
        "name": "clinica odontologica avenza implantes",
        "phone": "51981637146",
        "domain": "avenzaimplantes.com.br",
    },
)

_TRUE_VALUES = frozenset({"true", "1", "sim", "s", "yes"})
_FALSE_VALUES = frozenset({"false", "0", "não", "nao", "n", "no"})
_DOMAIN_RE = re.compile(
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}"
)


def _as_bool(value: object) -> bool:
    """Mantém a tabela do `_as_bool` original do pipeline para handoffs antigos."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value == 1
    text = str(value or "").strip().lower()
    if text in _TRUE_VALUES:
        return True
    if text in _FALSE_VALUES:
        return False
    return False


def _looks_like_host(host: str) -> bool:
    """Aceita apenas nomes de domínio, não texto de template ou IP solto."""
    return bool(_DOMAIN_RE.fullmatch(host))


def _host(value: object) -> str | None:
    """Extrai o host de uma URL completa ou de um endereço sem esquema."""
    text = str(value or "").strip()
    if not text or text == MISSING or "<" in text or ">" in text:
        return None
    if any(char.isspace() for char in text):
        return None
    if "://" not in text:
        text = f"http://{text}"
    host = (urlparse(text).hostname or "").lower().rstrip(".")
    host = host[4:] if host.startswith("www.") else host
    return host if _looks_like_host(host) else None


def _is_external_host(host: str | None) -> bool:
    if not host:
        return False
    return any(host == suffix or host.endswith(f".{suffix}") for suffix in SOCIAL_HOSTS)


def _check_value(raw: dict, checks: dict, key: str) -> object:
    """`site_checks` é a fonte atual; o campo antigo só serve de fallback."""
    if key in checks:
        return checks.get(key)
    return raw.get(key)


def _normalized_text(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = text.encode("ascii", "ignore").decode().casefold()
    return " ".join(re.findall(r"[a-z0-9]+", text))


def _digits(value: object) -> str:
    return "".join(char for char in str(value or "") if char.isdigit())


def _known_own_site(raw: dict) -> str | None:
    name = _normalized_text(raw.get("nome"))
    phone = _digits(raw.get("telefone"))
    for entry in KNOWN_OWN_SITES:
        if name == entry["name"] and phone == entry["phone"]:
            return entry["domain"]
    return None


def _own_domains(raw: dict, checks: dict) -> list[str]:
    """Domínios próprios apontados pelo Maps ou pela bio, na ordem observada."""
    domains: list[str] = []
    for key in ("maps_site_url", "instagram_bio_url"):
        host = _host(_check_value(raw, checks, key))
        if host and not _is_external_host(host) and host not in domains:
            domains.append(host)
    return domains


def evaluate_site_checks(raw: dict) -> tuple[bool, str, list[str]]:
    """Devolve `(site_confirmado, site_status, notas)` para um lead do handoff.

    Handoffs sem `site_checks` mantêm exatamente o comportamento anterior.
    """
    status = str(raw.get("site_status") or MISSING).strip() or MISSING
    confirmed = _as_bool(raw.get("site_confirmado", False))
    known = _known_own_site(raw)
    if known:
        return False, "SITE FUNCIONAL", [f"Site próprio conhecido: {known}."]
    checks = raw.get("site_checks")
    if not isinstance(checks, dict):
        return confirmed, status, []

    notes: list[str] = []
    unavailable: str | None = None

    for key in ("maps_site_url", "instagram_bio_url"):
        host = _host(_check_value(raw, checks, key))
        if _is_external_host(host):
            notes.append(f"Link {host} não é site próprio.")

    for domain in _own_domains(raw, checks):
        notes.append(f"Domínio próprio {domain} apontado como site.")
        return False, "SITE FUNCIONAL", notes

    candidates = checks.get("candidate_domains")
    for candidate in candidates if isinstance(candidates, list) else []:
        if not isinstance(candidate, dict):
            continue
        domain = _host(candidate.get("domain"))
        if not domain:
            continue
        if _is_external_host(domain):
            notes.append(f"Link {domain} não é site próprio.")
            continue
        dns = str(candidate.get("dns") or "").strip().lower()
        http = str(candidate.get("http") or "").strip().lower()

        if dns == "nxdomain":
            notes.append(f"Domínio {domain} sem DNS, descartado.")
            continue
        if http == "failed":
            unavailable = unavailable or domain
            continue
        # dns resolve com http desconhecido é dúvida: conta como site próprio.
        notes.append(f"Domínio {domain} responde como site próprio.")
        return False, "SITE FUNCIONAL", notes

    if unavailable:
        notes.append(f"Domínio {unavailable} falhou nas duas tentativas.")
        return False, "SITE INDISPONÍVEL", notes

    return confirmed, status, notes
