from pathlib import Path

PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "daily_run.md"


def test_prompt_documents_site_evidence_checklist():
    text = PROMPT.read_text(encoding="utf-8")
    for marker in ("maps_site_url", "instagram_bio_url", "candidate_domains", "DNS", "Linktree"):
        assert marker in text


def test_prompt_keeps_no_send_rule():
    text = PROMPT.read_text(encoding="utf-8")
    assert "Nunca envie mensagem sem autorização expressa" in text
