import json
from pathlib import Path

from src.site_checks import evaluate_site_checks


def _raw(**overrides):
    lead = {
        "nome": "Salão", "site_status": "SEM SITE", "site_confirmado": True,
        "maps_site_url": "https://instagram.com/salao",
        "instagram_bio_url": "wa.me/5551999999999",
        "site_checks": {
            "maps_site_url": "https://www.instagram.com/salao/",
            "instagram_bio_url": "https://wa.me/5551999999999",
            "public_search": "Facebook, Instagram e diretórios",
            "candidate_domains": [],
        },
    }
    lead.update(overrides)
    return lead


def test_legacy_handoff_without_checks_keeps_behavior():
    confirmed, status, notes = evaluate_site_checks({"site_status": "SEM SITE", "site_confirmado": "true"})
    assert (confirmed, status, notes) == (True, "SEM SITE", [])


def test_social_links_and_dead_domain_keep_absence_confirmed():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [{"domain": "salao.com.br", "dns": "nxdomain", "http": "not_tested"}]
    confirmed, status, notes = evaluate_site_checks(raw)
    assert (confirmed, status) == (True, "SEM SITE")
    assert any("instagram" in n.lower() for n in notes)


def test_nxdomain_candidate_is_discarded():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [{"domain": "salao.com.br", "dns": "nxdomain", "http": "not_tested"}]
    assert evaluate_site_checks(raw)[1] == "SEM SITE"


def test_functional_own_domain_rejects_sem_site():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [{"domain": "salao.com.br", "dns": "resolve", "http": "functional"}]
    confirmed, status, notes = evaluate_site_checks(raw)
    assert (confirmed, status) == (False, "SITE FUNCIONAL")
    assert any("salao.com.br" in n for n in notes)


def test_instagram_bio_own_domain_rejects_sem_site():
    raw = _raw()
    raw["site_checks"]["instagram_bio_url"] = "https://salao.com.br/"
    confirmed, status, _ = evaluate_site_checks(raw)
    assert (confirmed, status) == (False, "SITE FUNCIONAL")


def test_domain_failing_twice_is_unavailable():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [{"domain": "salao.com.br", "dns": "resolve", "http": "failed"}]
    confirmed, status, _ = evaluate_site_checks(raw)
    assert (confirmed, status) == (False, "SITE INDISPONÍVEL")


def test_unknown_own_domain_is_treated_as_functional():
    raw = _raw()
    raw["site_checks"]["maps_site_url"] = "https://outro-dominio.com.br/"
    confirmed, status, _ = evaluate_site_checks(raw)
    assert (confirmed, status) == (False, "SITE FUNCIONAL")


def test_shortener_bio_link_is_not_own_site():
    raw = _raw()
    raw["site_checks"]["instagram_bio_url"] = "https://bit.ly/ornei"
    assert evaluate_site_checks(raw)[:2] == (True, "SEM SITE")


def test_tiktok_bio_link_is_not_own_site():
    raw = _raw()
    raw["site_checks"]["instagram_bio_url"] = "https://www.tiktok.com/@ornei"
    assert evaluate_site_checks(raw)[:2] == (True, "SEM SITE")


def test_social_subdomain_is_not_own_site():
    raw = _raw()
    raw["site_checks"]["maps_site_url"] = "https://m.facebook.com/ornei"
    assert evaluate_site_checks(raw)[:2] == (True, "SEM SITE")


def test_social_host_as_candidate_is_discarded():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [
        {"domain": "instagram.com", "dns": "resolve", "http": "functional"}
    ]
    confirmed, status, notes = evaluate_site_checks(raw)
    assert (confirmed, status) == (True, "SEM SITE")
    assert any("instagram.com" in note for note in notes)


def test_template_placeholder_is_not_own_site():
    raw = _raw()
    raw["site_checks"]["maps_site_url"] = "<URL final do botão Site ou Não encontrado>"
    assert evaluate_site_checks(raw)[:2] == (True, "SEM SITE")


def test_invalid_candidate_entry_is_discarded():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [
        {"domain": "<dominio>", "dns": "resolve", "http": "functional"}
    ]
    assert evaluate_site_checks(raw)[:2] == (True, "SEM SITE")


def test_site_checks_take_precedence_over_stale_top_level_link():
    raw = _raw()
    raw["maps_site_url"] = "https://site-antigo.com.br/"
    raw["site_checks"]["maps_site_url"] = "https://www.instagram.com/salao/"
    assert evaluate_site_checks(raw)[:2] == (True, "SEM SITE")


def test_not_tested_http_keeps_doubt_as_functional():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [
        {"domain": "salao.com.br", "dns": "resolve", "http": "not_tested"}
    ]
    assert evaluate_site_checks(raw)[:2] == (False, "SITE FUNCIONAL")


def test_legacy_short_positive_string_keeps_confirmation():
    raw = {"site_status": "SEM SITE", "site_confirmado": "s"}
    assert evaluate_site_checks(raw)[:2] == (True, "SEM SITE")


def test_legacy_numeric_one_keeps_confirmation():
    raw = {"site_status": "SEM SITE", "site_confirmado": 1.0}
    assert evaluate_site_checks(raw)[:2] == (True, "SEM SITE")


def _avenza(**overrides):
    lead = {
        "nome": "Clínica Odontológica Avenza Implantes",
        "telefone": "(51) 98163-7146",
        "site_status": "SEM SITE",
        "site_confirmado": True,
    }
    lead.update(overrides)
    return lead


def test_known_avenza_site_overrides_legacy_handoff():
    confirmed, status, notes = evaluate_site_checks(_avenza())
    assert (confirmed, status) == (False, "SITE FUNCIONAL")
    assert any("avenzaimplantes.com.br" in note for note in notes)


def test_known_avenza_site_overrides_new_checks():
    raw = _avenza(site_checks={"candidate_domains": []})
    assert evaluate_site_checks(raw)[:2] == (False, "SITE FUNCIONAL")


def test_known_site_does_not_match_another_business():
    raw = _avenza(nome="Outra Clínica", telefone="(51) 99999-0000")
    assert evaluate_site_checks(raw)[:2] == (True, "SEM SITE")


def test_checked_in_avenza_lead_is_not_sem_site():
    path = Path(__file__).resolve().parents[1] / "data" / "handoff.json"
    leads = json.loads(path.read_text(encoding="utf-8"))["leads"]
    avenza = next(lead for lead in leads if lead["nome"].startswith("Clínica Odontológica Avenza"))
    assert evaluate_site_checks(avenza)[:2] == (False, "SITE FUNCIONAL")
