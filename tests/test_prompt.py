from pathlib import Path


def _text() -> str:
    return Path("prompts/daily_run.md").read_text(encoding="utf-8")


def test_daily_prompt_contains_required_rules():
    text = _text()
    for fragment in [
        "08h",
        "10",
        "SEM SITE",
        "Aguardando aprovação",
        "não enviar",
        "handoff.json",
        "pipeline.py",
    ]:
        assert fragment in text


def test_return_potential_has_single_authoritative_mapping():
    text = _text().lower()
    assert "return_potential" in text
    # Dependency-based rubric mapping must be present
    assert "30 se" in text and "agendamento" in text and "perfil público ativo" in text
    assert "20 se" in text and "perfil" in text and "escasso" in text
    assert "10 se" in text and "benefício marginal" in text
    # No conflicting segment-list-based alternative mapping
    assert "lista de segmentos de alta/média prioridade como mapeamento alternativo" in text or "não por lista de segmentos" in text
    assert "alta prioridade com perfil público ativo, 20 para alta prioridade com perfil escasso, 10 para os demais" not in text


def test_captacao_matches_scoring_and_pipeline_decides_cut():
    text = _text().lower()
    # Match src/scoring.py: 20 when potential >=20 and any direct channel present;
    # 10 when potential == 10 and direct channel present.
    assert "return_potential >= 20" in text or "potencial >= 20" in text or "retorno >= 20" in text
    assert "return_potential == 10" in text or "potencial == 10" in text or "retorno == 10" in text
    assert "telefone" in text and "whatsapp" in text
    # Final score/cut belongs to pipeline; agent should include verified SEM SITE leads.
    assert "src/pipeline.py" in text
    assert "inclua todo" in text and "sem site" in text
    assert "pipeline" in text


def test_second_verification_has_name_city_fallback_when_phone_missing():
    text = _text().lower()
    assert "telefone ausente" in text
    assert "nome + cidade" in text


def test_contatos_example_is_subset_placeholder():
    text = _text()
    assert '"contatos": ["telefone","whatsapp","instagram"]' not in text.replace(" ", "")
    assert "<subset" in text.lower() or "subconjunto dos presentes" in text.lower()


def test_site_funcional_goes_to_secondary_sheet():
    text = _text().upper()
    # Rule should explicitly name SITE FUNCIONAL as going to secundários
    assert ("SITE FUNCIONAL" in text) and (
        ("SECUNDÁRIOS" in text) or ("SECUNDARIOS" in text)
    )
    assert ("SITE FUNCIONAL" in text) and (
        ("VÃO PARA SECUNDÁRIOS" in text)
        or ("VÃO PARA SECUNDARIOS" in text)
        or ("VAI PARA SECUNDÁRIOS" in text)
        or ("VAI PARA SECUNDARIOS" in text)
    )


def test_prompt_states_literal_pipeline_command():
    assert "Execute: `python src/pipeline.py`." in _text()


def test_prompt_says_pipeline_consumes_the_handoff():
    text = _text().lower()
    assert ("data/handoff.json" in text) and ("o pipeline fará validação" in text)