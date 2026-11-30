# Checklist de site + landing da Ornei — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) ou superpowers:executing-plans para executar este plano tarefa a tarefa. Passos usam checkbox (`- [ ]`).

**Goal:** Tornar a classificação `SEM SITE` à prova de links sociais e domínios mortos, e entregar uma landing local da Ornei Cabeleireiros com dados verificáveis.

**Architecture:** Duas frentes independentes no mesmo plano, executadas em sequência. A checagem de evidências vira um módulo puro (`src/site_checks.py`) consumido pelo pipeline antes da pontuação; o prompt do agente passa a descrever exatamente como coletar essas evidências. A landing é um site estático separado em `sites/ornei-cabeleireiros/`, sem build e sem backend.

**Tech Stack:** Python 3.15, pytest, openpyxl; HTML5, CSS moderno, JavaScript mínimo, Google Fonts.

**Spec:** `docs/superpowers/specs/2026-11-29-ornei-checklist-landing-design.md`

## Global Constraints

- "Nada é inventado. Dado ausente deve ser registrado literalmente como `Não encontrado`."
- "Não tratar Instagram, Facebook, WhatsApp, Linktree ou diretórios como site próprio."
- Meta diária inalterada: até 10 leads, corte ≥ 60, dedup por nome+telefone+cidade, status `Aguardando aprovação`.
- Nenhum envio de WhatsApp, publicação de site, contratação de domínio ou pagamento sem aprovação individual.
- Nenhuma credencial no front-end; a landing não tem formulário, API ou chave.
- Handoffs sem `site_checks` devem continuar sendo processados exatamente como hoje.
- Landing sem números, depoimentos ou fotos inventadas; fotos usadas são as públicas do próprio Instagram e ficam marcadas como provisórias.

## Review Focus

- Campo "Site" do Maps apontando para Instagram não pode virar site próprio → teste `test_social_links_and_dead_domain_keep_absence_confirmed` (Task 1).
- Domínio de diretório sem DNS (`orneicabeleireiros.com.br`) não pode gerar `SITE FUNCIONAL` → teste `test_nxdomain_candidate_is_discarded` (Task 1).
- Domínio funcional na bio do Instagram precisa rebaixar o lead para secundário → teste `test_instagram_bio_own_domain_rejects_sem_site` (Task 1) e `test_pipeline_routes_functional_domain_to_secondary` (Task 2).
- Handoff antigo sem o novo campo não pode perder leads → teste `test_legacy_handoff_without_checks_keeps_behavior` (Task 1).
- Landing não pode conter números/depoimentos inventados nem links quebrados → `test_landing_uses_only_verified_claims` e `test_landing_local_assets_exist` (Task 4).

---

### Task 1: Módulo puro de evidências de site

**Files:**
- Create: `src/site_checks.py`
- Test: `tests/test_site_checks.py`

**Interfaces:**
- Consumes: dict cru do lead em `data/handoff.json`, com chave opcional `site_checks`.
- Produces: `evaluate_site_checks(raw: dict) -> tuple[bool, str, list[str]]` = `(confirmado, site_status, notas)`; `SOCIAL_HOSTS` para reuso no prompt.

- [ ] **Step 1: Escrever os testes falhas**

```python
from src.site_checks import evaluate_site_checks

def _raw(**overrides):
    lead = {
        "nome": "Salão", "site_status": "SEM SITE", "site_confirmado": True,
        "maps_site_url": "https://instagram.com/salao",
        "instagram_bio_url": "wa.me/5551999999999",
        "site_checks": {
            "maps_site_url": "https://www.instagram.com/salao/",
            "instagram_bio_url": "https://wa.me/5551999999999",
            "public_search": "Facebook, Instagram e diretórios",
            "candidate_domains": [],
        },
    }
    lead.update(overrides)
    return lead

def test_legacy_handoff_without_checks_keeps_behavior():
    confirmed, status, notes = evaluate_site_checks({"site_status": "SEM SITE", "site_confirmado": "true"})
    assert (confirmed, status, notes) == (True, "SEM SITE", [])

def test_social_links_and_dead_domain_keep_absence_confirmed():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [{"domain": "salao.com.br", "dns": "nxdomain", "http": "not_tested"}]
    confirmed, status, notes = evaluate_site_checks(raw)
    assert (confirmed, status) == (True, "SEM SITE")
    assert any("instagram" in n.lower() for n in notes)

def test_nxdomain_candidate_is_discarded():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [{"domain": "salao.com.br", "dns": "nxdomain", "http": "not_tested"}]
    assert evaluate_site_checks(raw)[1] == "SEM SITE"

def test_functional_own_domain_rejects_sem_site():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [{"domain": "salao.com.br", "dns": "resolve", "http": "functional"}]
    confirmed, status, notes = evaluate_site_checks(raw)
    assert (confirmed, status) == (False, "SITE FUNCIONAL")
    assert any("salao.com.br" in n for n in notes)

def test_instagram_bio_own_domain_rejects_sem_site():
    raw = _raw()
    raw["site_checks"]["instagram_bio_url"] = "https://salao.com.br/"
    confirmed, status, _ = evaluate_site_checks(raw)
    assert (confirmed, status) == (False, "SITE FUNCIONAL")

def test_domain_failing_twice_is_unavailable():
    raw = _raw()
    raw["site_checks"]["candidate_domains"] = [{"domain": "salao.com.br", "dns": "resolve", "http": "failed"}]
    confirmed, status, _ = evaluate_site_checks(raw)
    assert (confirmed, status) == (False, "SITE INDISPONÍVEL")

def test_unknown_own_domain_is_treated_as_functional():
    raw = _raw()
    raw["site_checks"]["maps_site_url"] = "https://outro-dominio.com.br/"
    confirmed, status, _ = evaluate_site_checks(raw)
    assert (confirmed, status) == (False, "SITE FUNCIONAL")
```

- [ ] **Step 2: Rodar e confirmar falha**

Run: `pytest tests/test_site_checks.py -v`
Expected: FAIL com `ModuleNotFoundError: src.site_checks`

- [ ] **Step 3: Implementar `src/site_checks.py`**

Expor `SOCIAL_HOSTS` (instagram.com, facebook.com, wa.me, whatsapp.com, linktr.ee, beacons.ai, maptons.com, nainter.net) e `evaluate_site_checks(raw: dict) -> tuple[bool, str, list[str]]`. Regras: sem `site_checks` → devolver valor bruto e notas vazias; extrair hosts próprios de `maps_site_url` e `instagram_bio_url` (remover `www.`); hosts sociais/diretórios não contam; candidato `dns=nxdomain` é descartado; `dns=resolve` + `http=failed` ⇒ `SITE INDISPONÍVEL`; `http=functional` ou domínio próprio sem candidato ⇒ `SITE FUNCIONAL`; caso contrário manter `site_confirmado` bruto e `site_status` bruto. Notas sempre curtas, em PT-BR, com o domínio envolvido.

- [ ] **Step 4: Rodar testes**

Run: `pytest tests/test_site_checks.py -v`
Expected: PASS (7 testes)

- [ ] **Step 5: Commit**

```bash
git add src/site_checks.py tests/test_site_checks.py
git commit -m "feat: valida evidências de site antes de classificar SEM SITE"
```

### Task 2: Integrar evidências ao pipeline

**Files:**
- Modify: `src/pipeline.py:167-182` (cálculo de `site_status`/`site_confirmado`) e `src/pipeline.py:196-217` (`lead_row`/notas)
- Modify: `tests/test_pipeline.py` ( acrescentar 2 testes ao final)
- Test: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `evaluate_site_checks` da Task 1; `score_lead`, `is_qualified`, `append_leads`, `build_stats` existentes.
- Produces: `run_pipeline(...)` inalterado na assinatura; `lead_row["justificativas"]` passa a incluir notas de checagem.

- [ ] **Step 1: Escrever os testes falhas**

```python
def test_pipeline_routes_functional_domain_to_secondary(tmp_path: Path):
    lead = _lead("Com Domínio", "(51) 99999-1234")
    lead["site_checks"] = {
        "maps_site_url": "https://www.instagram.com/salao/",
        "instagram_bio_url": "Não encontrado",
        "public_search": "Instagram e diretórios",
        "candidate_domains": [{"domain": "salao.com.br", "dns": "resolve", "http": "functional"}],
    }
    _write_handoff(tmp_path / "h.json", [lead])
    wb = tmp_path / "p.xlsx"
    stats = run_pipeline(tmp_path / "h.json", wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    assert stats["qualificadas"] == 0
    assert stats["sem_site"] == 0
    assert read_rows(wb) == []
    book = load_workbook(wb)
    secondary = [row[2] for row in book["Secundários"].iter_rows(min_row=2, values_only=True) if row[2]]
    book.close()
    assert secondary == ["Com Domínio"]

def test_pipeline_records_check_notes_in_observations(tmp_path: Path):
    lead = _lead("Sem Site", "(51) 99999-1234")
    lead["site_checks"] = {
        "maps_site_url": "https://www.instagram.com/salao/",
        "instagram_bio_url": "https://wa.me/5551999999999",
        "public_search": "Facebook e diretórios",
        "candidate_domains": [{"domain": "salao.com.br", "dns": "nxdomain", "http": "not_tested"}],
    }
    _write_handoff(tmp_path / "h.json", [lead])
    wb = tmp_path / "p.xlsx"
    run_pipeline(tmp_path / "h.json", wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    assert "instagram" in read_rows(wb)[0]["Observações"].lower()
    assert "sem dns" in read_rows(wb)[0]["Observações"].lower()
```

- [ ] **Step 2: Rodar e confirmar falha**

Run: `pytest tests/test_pipeline.py::test_pipeline_routes_functional_domain_to_secondary tests/test_pipeline.py::test_pipeline_records_check_notes_in_observations -v`
Expected: FAIL (o lead com domínio funcional ainda entra como `SEM SITE` e as notas não aparecem)

- [ ] **Step 3: Implementar a integração**

Importar `evaluate_site_checks` em `src/pipeline.py`; substituir a leitura isolada de `site_status`/`site_confirmado` pelo retorno da função; estender `notes` com as notas devolvidas antes de montar `lead_row`. Não alterar rubrica, colunas, dedup, limite diário nem mensagens.

- [ ] **Step 4: Rodar toda a suíte**

Run: `pytest -q`
Expected: PASS, sem regressão nos testes existentes

- [ ] **Step 5: Commit**

```bash
git add src/pipeline.py tests/test_pipeline.py
git commit -m "feat: pipeline rebaixa leads com site próprio evidenciado"
```

### Task 3: Checklist executável no prompt diário

**Files:**
- Modify: `prompts/daily_run.md:35-45` (seção 4), `prompts/daily_run.md:69-97` (schema do handoff), `prompts/daily_run.md:101-109` (QA)
- Test: `tests/test_daily_run_prompt.py` (novo)

**Interfaces:**
- Consumes: chaves de `site_checks` definidas na Task 1.
- Produces: prompt com instruções e schema alinhados ao pipeline.

- [ ] **Step 1: Escrever o teste falho**

```python
from pathlib import Path

PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "daily_run.md"

def test_prompt_documents_site_evidence_checklist():
    text = PROMPT.read_text(encoding="utf-8")
    for marker in ("maps_site_url", "instagram_bio_url", "candidate_domains", "DNS", "Linktree"):
        assert marker in text

def test_prompt_keeps_no_send_rule():
    text = PROMPT.read_text(encoding="utf-8")
    assert "Nunca envie mensagem sem autorização expressa" in text
```

- [ ] **Step 2: Rodar e confirmar falha**

Run: `pytest tests/test_daily_run_prompt.py -v`
Expected: FAIL por markers ausentes

- [ ] **Step 3: Atualizar o prompt**

Na seção 4, descrever as quatro checagens (destino do botão "Site" do Maps, bio do Instagram oficial, busca por nome+telefone+cidade, DNS/HTTP de domínios citados) e as regras de rejeição (sociais/encurtadores/diretórios nunca contam; domínio sem DNS é morto; na dúvida, `SITE FUNCIONAL`). No schema da seção 7, acrescentar `site_checks` opcional com os quatro campos. Na QA, exigir que a evidência esteja registrada para todo `SEM SITE`.

- [ ] **Step 4: Rodar testes**

Run: `pytest tests/test_daily_run_prompt.py -v && pytest -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add prompts/daily_run.md tests/test_daily_run_prompt.py
git commit -m "docs: checklist de site no prompt diário"
```

### Task 4: Landing estática da Ornei

**Files:**
- Create: `sites/ornei-cabeleireiros/index.html`
- Create: `sites/ornei-cabeleireiros/assets/css/tokens.css`, `base.css`, `components.css`, `sections.css`
- Create: `sites/ornei-cabeleireiros/assets/js/main.js`
- Create: `sites/ornei-cabeleireiros/assets/img/*.jpg` (fotos públicas do Instagram da Ornei, otimizadas)
- Create: `sites/ornei-cabeleireiros/README.md` (fontes, provisionamento das imagens, como abrir)
- Test: `tests/test_landing.py` (novo)

**Interfaces:**
- Consumes: dados verificados no design; paleta observada; fotos do Instagram oficial.
- Produces: `index.html` com `id`s `#servicos`, `#estrutura`, `#localizacao`, `#contato`, link `wa.me/5551981146669`.

- [ ] **Step 1: Escrever os testes falhos**

```python
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "sites" / "ornei-cabeleireiros"

def test_landing_uses_only_verified_claims():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert "wa.me/5551981146669" in html
    assert "Rua Côrte Real, 128" in html
    assert "Novo Hamburgo" in html
    for invented in ("5.0", "404 avaliações", "309 avaliações", "depoimento"):
        assert invented not in html

def test_landing_local_assets_exist():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    for ref in ("tokens.css", "base.css", "components.css", "sections.css", "main.js"):
        assert ref in html
    for asset in SITE.glob("assets/img/*.jpg"):
        assert asset.stat().st_size > 10_000
    assert list(SITE.glob("assets/img/*.jpg"))
```

- [ ] **Step 2: Rodar e confirmar falha**

Run: `pytest tests/test_landing.py -v`
Expected: FAIL por arquivos ausentes

- [ ] **Step 3: Implementar HTML e CSS**

Escrever `index.html` com: `lang="pt-BR"`, title/meta/OG, JSON-LD `LocalBusiness` sem avaliações, skip link, header com navegação e CTA, hero com foto e dois CTAs, serviços em lista numerada (CORTE, UNHAS, MECHAS/COR, PRODUÇÕES, PROTOC. FACIAL, DEPILAÇÕES, PODOLOGIA, MASSAGEM), bloco de história/estrutura com a frase "Há mais de 31 anos, com você" atribuída ao próprio Instagram, localização com endereço/horário do bio, CTA final e footer. CSS: tokens com a paleta do design, mobile-first, foco visível, `prefers-reduced-motion`; proibidos gradiente roxo/azul, glassmorphism, fileiras de 3/4 cards, emojis como interface, sombras exageradas e animação decorativa. JS: apenas menu mobile e ano no footer; href do WhatsApp já no HTML. Fontes com `display=swap` e nenhuma dependência externa além do Google Fonts.

- [ ] **Step 4: Preparar imagens e README**

Baixar 4 fotos públicas já identificadas no Instagram da Ornei, redimensionar para no máximo 1400 px e salvar como JPEG em `assets/img/`, com nomes descritivos. `README.md` deve listar origem de cada foto, aviso de uso provisório e o comando para abrir o site localmente.

- [ ] **Step 5: Rodar testes**

Run: `pytest tests/test_landing.py -v && pytest -q`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add sites/ornei-cabeleireiros tests/test_landing.py
git commit -m "feat: landing local da Ornei Cabeleireiros"
```

### Task 5: Verificação visual e funcional da landing

**Files:** nenhum (verificação apenas; correções voltam para Task 4)

**Interfaces:**
- Consumes: site da Task 4 servido em `http://localhost:8765`.
- Produces: registro dos testes executados e limitações no relatório final.

- [ ] **Step 1: Subir servidor local**

Run: `python -m http.server 8765 --directory sites/ornei-cabeleireiros`
Expected: servidor ativo em segundo plano

- [ ] **Step 2: Checar desktop e console**

Abrir `http://localhost:8765` no navegador com allowlist de `http://localhost:8765`; capturar snapshot, conferir headings, links e ausência de erros no console.

- [ ] **Step 3: Checar mobile**

Emular viewport 375×812; conferir menu, quebras de texto, botões tocáveis e ausência de rolagem horizontal.

- [ ] **Step 4: Fechar servidor e tab**

Encerrar o servidor e fechar as abas abertas. Registrar o que foi e o que não foi testado.
