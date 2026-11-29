from src.messages import build_message

def test_message_uses_exact_name_and_segment():
    msg = build_message("Barbearia São João", "barbearia", "perfil ativo sem site próprio")
    assert msg.startswith("Olá")
    assert "Barbearia São João" in msg
    assert "barbearia" in msg.lower()
    assert "Christiano" in msg
    assert msg.rstrip().endswith("?")
    assert len(msg.splitlines()) <= 8
    assert "garantido" not in msg.lower()


def test_segment_matching_uses_tokens_not_substrings():
    msg = build_message("Consultoria RH", "Recursos Humanos", "perfil sem site próprio")
    assert "apresentar os cursos" not in msg
    assert "vitrine clara dos serviços" in msg


def test_segment_plural_and_variant_hints():
    pets = build_message("Clínica Aurora", "Clínicas Veterinárias", "sem site")
    assert "divulgar os serviços e facilitar agendamentos" in pets
    assert "explicar os serviços" in build_message("Exemplo", "refrigerações", "sem site")
    assert "mostrar trabalhos" in build_message("Exemplo", "construções", "sem site")
    assert "mostrar trabalhos" in build_message("Exemplo", "decorações", "sem site")
    assert "transmitir confiança" in build_message("Exemplo", "psicologia", "sem site")


def test_opportunity_punctuation_and_empty_value():
    msg = build_message("Barber", "barbearia", "perfil ativo sem site próprio!")
    assert "Notei uma oportunidade: perfil ativo sem site próprio." in msg
    assert "!." not in msg
    question = build_message("Barber", "barbearia", "sem site?")
    assert "Notei uma oportunidade: sem site." in question
    empty = build_message("Barber", "barbearia", "  ...  ")
    assert "oportunidade:" not in empty
    assert "Notei uma oportunidade: ." not in empty
    assert empty.rstrip().endswith("?")


def test_introduction_uses_grammatical_first_person():
    msg = build_message("Barber", "barbearia", "perfil ativo sem site próprio")
    assert "Sou Christiano, desenvolvo sites profissionais" in msg
    assert "desenvolvimento sites" not in msg


def test_missing_or_sentinel_opportunity_never_leaks_placeholder():
    for opportunity in ("", "   ", "...", "Não encontrado", None):
        msg = build_message("Barber", "barbearia", opportunity)
        assert "Não encontrado" not in msg
        assert "Notei uma oportunidade: ." not in msg
        assert 6 <= len(msg.splitlines()) <= 8
        assert msg.rstrip().endswith("?")
