from src.validate import normalize_phone, normalize_key, validate_lead
from src.config import MISSING


def test_phone_formats_valid_brazilian_numbers():
    assert normalize_phone("(51) 99999-1234") == "(51) 99999-1234"
    assert normalize_phone("51988887777") == "(51) 98888-7777"
    assert normalize_phone("51 3321 4455") == "(51) 3321-4455"


def test_missing_fields_becam_sentinel_and_name_is_required():
    assert normalize_phone("") == MISSING
    assert normalize_phone(None) == MISSING
    clean, errors = validate_lead({"nome": "", "cidade": "Canoas", "telefone": ""})
    assert errors == ["nome_ausente"]
    clean, errors = validate_lead({"nome": "Barber", "cidade": "Canoas", "telefone": ""})
    assert errors == []
    assert clean["telefone"] == MISSING


def test_dedup_key_ignores_accents_and_uses_name_city_when_phone_missing():
    a = normalize_key("Barbearia São João", "(51) 99999-1234", "Porto Alegre")
    b = normalize_key("barbearia sao joao", "51999991234", "porto alegre")
    assert a == b
    c = normalize_key("Barbearia São João", MISSING, "Porto Alegre")
    d = normalize_key("barbearia sao joao", MISSING, "Porto Alegre")
    assert c == d
