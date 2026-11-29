from src.config import COLUMNS, CITIES, STATUSES, SEGMENTS_HIGH, QUALIFYING_SCORE, MAX_LEADS


def test_columns_are_the_24_from_spec_in_order():
    assert len(COLUMNS) == 24
    assert COLUMNS[0] == "ID"
    assert COLUMNS[1] == "Data da prospecção"
    assert COLUMNS[13] == "Situação do site"
    assert COLUMNS[21] == "Status da prospecção"
    assert COLUMNS[23] == "Observações"


def test_spec_constants():
    assert "Porto Alegre" in CITIES
    assert "Sapiranga" in CITIES
    assert len(SEGMENTS_HIGH) == 14
    assert "Aguardando aprovação" in STATUSES
    assert "Não contatar" in STATUSES
    assert QUALIFYING_SCORE == 60
    assert MAX_LEADS == 10
