from src.scoring import score_lead, classify, is_qualified

def test_rubric_bands():
    assert classify(80) == "excelente"
    assert classify(60) == "boa"
    assert classify(59) == "moderada"
    assert classify(39) == "não priorizar"

def test_score_uses_verified_evidence_and_explains_it():
    score, notes = score_lead({
        "return_potential": 30,
        "reviews": 60,
        "rating": 4.7,
        "site_absence_confirmed": True,
        "contact_channels": ["telefone", "whatsapp", "instagram"],
        "has_instagram": True,
    })
    assert score == 100
    assert len(notes) == 5
    assert all(isinstance(n, str) and n for n in notes)

def test_is_qualified_rejects_non_sem_site_and_low_score():
    assert is_qualified("SEM SITE", 60) is True
    assert is_qualified("SEM SITE", 59) is False
    assert is_qualified("SITE DESATUALIZADO", 95) is False
    assert is_qualified("SITE FUNCIONAL", 100) is False
