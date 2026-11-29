from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "sites" / "ornei-cabeleireiros"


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
