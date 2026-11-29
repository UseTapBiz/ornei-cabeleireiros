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
