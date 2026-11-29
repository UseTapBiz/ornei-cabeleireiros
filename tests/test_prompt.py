from pathlib import Path


def test_daily_prompt_contains_required_rules():
    text = Path("prompts/daily_run.md").read_text(encoding="utf-8")
    for fragment in ["08h", "10", "SEM SITE", "Aguardando aprovação", "não enviar", "handoff.json", "pipeline.py"]:
        assert fragment in text
