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
    raw["maps_site_url"] = "https://outro-dominio.com.br/"
    confirmed, status, _ = evaluate_site_checks(raw)
    assert (confirmed, status) == (False, "SITE FUNCIONAL")
