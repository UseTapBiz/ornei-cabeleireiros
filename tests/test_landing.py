import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "sites" / "ornei-cabeleireiros"


def _jpeg_size(path: Path) -> tuple[int, int]:
    """Lê a dimensão real do JPEG sem dependências externas."""
    data = path.read_bytes()
    index = 2
    markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while index < len(data) - 9:
        if data[index] != 0xFF:
            index += 1
            continue
        marker = data[index + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7 or marker == 0x01:
            index += 2
            continue
        length = int.from_bytes(data[index + 2 : index + 4], "big")
        if marker in markers:
            height = int.from_bytes(data[index + 5 : index + 7], "big")
            width = int.from_bytes(data[index + 7 : index + 9], "big")
            return width, height
        index += 2 + length
    raise AssertionError(f"SOF não encontrado em {path}")


def test_landing_uses_only_verified_claims():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert "wa.me/5551981146669" in html
    assert "Rua Côrte Real, 128" in html
    assert "Novo Hamburgo" in html
    for invented in ("5.0", "404 avaliações", "309 avaliações", "depoimento"):
        assert invented not in html


def test_landing_declares_favicon():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert '<link rel="icon"' in html


def test_landing_local_assets_exist():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    for ref in ("tokens.css", "base.css", "components.css", "sections.css", "main.js"):
        assert ref in html
    for asset in SITE.glob("assets/img/*.jpg"):
        assert asset.stat().st_size > 10_000
    assert list(SITE.glob("assets/img/*.jpg"))


def test_landing_json_ld_is_local_business_without_rating():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    match = re.search(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html, re.S)
    assert match, "JSON-LD ausente"
    data = json.loads(match.group(1))
    assert data["@type"] == "LocalBusiness"
    assert "aggregateRating" not in data
    assert "canonical" not in html
    assert 'rel="canonical"' not in html


def test_every_local_reference_resolves():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    refs = re.findall(r'(?:src|href)="([^"]+)"', html)
    local = [
        ref.split("?", 1)[0]
        for ref in refs
        if not ref.startswith(("http://", "https://", "#", "mailto:", "data:"))
    ]
    assert local
    for ref in local:
        assert (SITE / ref).is_file(), ref


def test_declared_image_dimensions_match_files():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    images = re.findall(r'<img[^>]+src="([^"]+\.jpg)"[^>]*width="(\d+)"[^>]*height="(\d+)"', html)
    assert len(images) == 4
    for src, width, height in images:
        assert (int(width), int(height)) == _jpeg_size(SITE / src), src


def test_parking_claim_stays_at_documented_scope():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert "estacionamento por conta" in html
    assert "placa" not in html
