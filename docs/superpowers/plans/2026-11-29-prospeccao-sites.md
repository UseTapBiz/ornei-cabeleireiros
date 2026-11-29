# Prospecção Comercial de Sites Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rodar diariamente às 08h (Brasília), pesquisar empresas sem site em Porto Alegre/região, registrar até 10 leads qualificados numa planilha local com mensagens prontas para aprovação e entregar relatório diário.

**Architecture:** Partes determinísticas (validação, pontuação, mensagem, planilha, relatório) ficam em módulos Python pequenos e testáveis. A parte de pesquisa é feita pelo agente no navegador real e entregue a esses módulos por um arquivo `data/handoff.json`. Uma automation do OpenCode dispara o prompt diário na sessão atual; o prompt manda o agente pesquisar, escrever o handoff e executar `src/pipeline.py`.

**Tech Stack:** Python 3.15, `openpyxl` 3.1.5, `pytest`, OpenCode automation (`cron`), browse MCP.

**Spec:**
- `docs/superpowers/specs/2026-11-29-prospeccao-sites-design.md`
- `docs/superpowers/specs/2026-11-29-prospeccao-sites-requisitos.md`

## Global Constraints

- Fuso `America/Sao_Paulo`; execução diária às 08h; até 10 novas empresas qualificadas por dia.
- Fuso e horários registrados em cada prospecção; nunca repetir empresa já cadastrada.
- As 24 colunas do spec, na ordem exata, em `COLUMNS`.
- Status exatos do spec; lead novo entra como `Aguardando aprovação`; agente nunca altera status de linha existente.
- Nenhuma mensagem é enviada automaticamente; integração com WhatsApp, se houver, exige aprovação individual.
- `SEM SITE` exige duas verificações: perfil sem site e busca pública por nome + telefone + cidade.
- Instagram, Facebook, WhatsApp, Linktree e diretórios não são site próprio.
- Dado não encontrado é gravado literalmente como `Não encontrado`; nada é inventado para completar meta.
- Coleta apenas em páginas públicas no navegador real; sem burlar captcha ou anti-bot; se bloquear, parar e avisar.
- Diretório não é repositório git: não há etapas de `git commit` neste plano.
- Campo ausente não é deduzido; em caso de dúvida sobre site, classificar como `SITE FUNCIONAL`.

## Review Focus

1. **Campo ausente transformado em chute** (telefone ou nota inventados) — `tests/test_validate.py::test_missing_fields_becam_sentinel_and_name_is_required`.
2. **Empresa repetida sobrescrevendo cadastro anterior** — `tests/test_sheet.py::test_append_leads_skips_existing_keys`.
3. **Empresa com site funcional ocupando uma das 10 vagas** — `tests/test_scoring.py::test_is_qualified_rejects_non_sem_site_and_low_score`.
4. **Mensagem genérica ou com nome comercial errado** — `tests/test_messages.py::test_message_uses_exact_name_and_segment`.
5. **Relatório com contadores ou média errados** — `tests/test_report.py::test_build_stats_counts_and_average`.

---

### Task 1: Setup e constantes

**Files:**
- Create: `requirements.txt`
- Create: `src/__init__.py`
- Create: `src/config.py`
- Create: `tests/test_config.py`

**Interfaces:**
- Produces: `src/config.py` com `COLUMNS: tuple[str, ...]`, `CITIES`, `SEGMENTS_HIGH`, `SEGMENTS_MEDIUM`, `STATUSES: tuple[str, ...]`, `MISSING: str`, `INITIAL_STATUS: str`, `QUALIFYING_SCORE: int`, `MAX_LEADS: int`, `WORKBOOK: Path`, `HANDOFF: Path`, `REPORT_DIR: Path`.

- [ ] **Step 1: Criar `requirements.txt` com `openpyxl==3.1.5` e `pytest>=8`**

- [ ] **Step 2: Instalar dependências**

Run: `python -m pip install -r requirements.txt`
Expected: `Successfully installed ... openpyxl-3.1.5 ... pytest-...`

- [ ] **Step 3: Escrever o teste que falha**

```python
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
```

- [ ] **Step 4: Rodar o teste e confirmar falha**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'src.config'`

- [ ] **Step 5: Implementar `src/config.py`**

Copiar as 24 colunas, as 14 cidades (Porto Alegre mais 13 da região), os 14 segmentos de alta prioridade, os 16 de média, os 11 status e os caminhos `prospeccao.xlsx`, `data/handoff.json`, `relatorios` exatamente como no arquivo de requisitos. `MISSING = "Não encontrado"`, `INITIAL_STATUS = "Aguardando aprovação"`.

- [ ] **Step 6: Rodar o teste e confirmar passagem**

Run: `python -m pytest tests/test_config.py -v`
Expected: PASS (2 testes)

---

### Task 2: Validação de dados

**Files:**
- Create: `src/validate.py`
- Create: `tests/test_validate.py`

**Interfaces:**
- Consumes: `MISSING` de `src/config.py`.
- Produces: `normalize_phone(raw: str | None) -> str`, `normalize_key(name: str, phone: str, city: str) -> str`, `validate_lead(raw: dict) -> tuple[dict, list[str]]`. `validate_lead` retorna o lead limpo e uma lista de erros; nome ausente gera erro `nome_ausente`.

- [ ] **Step 1: Escrever os testes que falham**

```python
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
```

- [ ] **Step 2: Rodar os testes e confirmar falha**

Run: `python -m pytest tests/test_validate.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'src.validate'`

- [ ] **Step 3: Implementar `src/validate.py`**

`normalize_phone`: manter só dígitos; 11 dígitos → `(DD) 9XXXX-XXXX`, 10 dígitos → `(DD) XXXX-XXXX`, DDD entre 11 e 99; qualquer outro caso → `MISSING`. `normalize_key`: minúsculas, remover acentos com `unicodedata.normalize("NFKD")` e pontuação, separar por `|`; se telefone for `MISSING`, usar só nome + cidade. `validate_lead`: copiar o dict, normalizar `nome`, `cidade`, `telefone` e `whatsapp`, preencher demais campos ausentes com `MISSING` e retornar erros.

- [ ] **Step 4: Rodar os testes e confirmar passagem**

Run: `python -m pytest tests/test_validate.py -v`
Expected: PASS (3 testes)

---

### Task 3: Pontuação e classificação

**Files:**
- Create: `src/scoring.py`
- Create: `tests/test_scoring.py`

**Interfaces:**
- Consumes: `QUALIFYING_SCORE` de `src/config.py`.
- Produces: `score_lead(evidence: dict) -> tuple[int, list[str]]`, `classify(score: int) -> str`, `is_qualified(site_status: str, score: int) -> bool`. Chaves de `evidence`: `return_potential` (int 30/20/10), `reviews` (int), `rating` (float), `site_absence_confirmed` (bool), `contact_channels` (list[str]), `has_instagram` (bool). `classify` retorna `excelente`, `boa`, `moderada` ou `não priorizar`.

- [ ] **Step 1: Escrever os testes que falham**

```python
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
```

- [ ] **Step 2: Rodar os testes e confirmar falha**

Run: `python -m pytest tests/test_scoring.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'src.scoring'`

- [ ] **Step 3: Implementar `src/scoring.py`**

Reputação: 20 com `reviews >= 50` e `rating >= 4.5`; 15 com `10 <= reviews <= 49` e `rating >= 4.0`; 10 com `1 <= reviews <= 9`; 0 se `reviews == 0`. Ausência: 20 se confirmada, senão 0. Captação (decisão de pre-flight, a regra do spec era ambígua): 20 se houver pelo menos um canal direto (telefone ou whatsapp) e `return_potential >= 20`; 10 se houver canal direto mas `return_potential == 10`; 0 se não houver canal. Contato: 10 com telefone + whatsapp + instagram, 5 com telefone ou whatsapp, 0 sem contato direto. Cada componente gera uma nota curta com o dado usado.

- [ ] **Step 4: Rodar os testes e confirmar passagem**

Run: `python -m pytest tests/test_scoring.py -v`
Expected: PASS (3 testes)

---

### Task 4: Mensagens personalizadas

**Files:**
- Create: `src/messages.py`
- Create: `tests/test_messages.py`

**Interfaces:**
- Consumes: nome comercial, segmento, oportunidade observada e o nome do profissional (`Christiano`) como argumentos.
- Produces: `build_message(name: str, segment: str, opportunity: str, professional: str = "Christiano") -> str`.

- [ ] **Step 1: Escrever o teste que falha**

```python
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
```

- [ ] **Step 2: Rodar o teste e confirmar falha**

Run: `python -m pytest tests/test_messages.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'src.messages'`

- [ ] **Step 3: Implementar `src/messages.py`**

Montar texto em PT-BR com saudação, apresentação de `professional`, menção explícita ao `segment`, a `opportunity` recebida como oportunidade observada, benefício do site e pergunta final terminando em `?`. Sem promessa de resultado e sem afirmar perda de clientes. O texto é um ponto de partida; o agente pode refinar a mensagem no handoff, desde que mantenha nome, segmento e pergunta final.

- [ ] **Step 4: Rodar o teste e confirmar passagem**

Run: `python -m pytest tests/test_messages.py -v`
Expected: PASS (1 teste)

---

### Task 5: Planilha

**Files:**
- Create: `src/sheet.py`
- Create: `tests/test_sheet.py`

**Interfaces:**
- Consumes: `COLUMNS`, `INITIAL_STATUS`, `MISSING` de `src/config.py`; `normalize_key` de `src/validate.py`.
- Produces: `init_workbook(path: Path) -> None`, `read_rows(path: Path) -> list[dict]`, `append_leads(path: Path, leads: list[dict]) -> list[str]`. `append_leads` retorna os IDs inseridos e nunca sobrescreve linha existente; chave de dedup é o valor de `normalize_key` aplicado a nome/telefone/cidade, gravado em `Observações` como `key=<...>; <justificativas>`.

- [ ] **Step 1: Escrever os testes que falham**

```python
from pathlib import Path
from openpyxl import load_workbook
from src.sheet import init_workbook, read_rows, append_leads
from src.config import COLUMNS, INITIAL_STATUS

def test_init_workbook_creates_tabs_headers_freeze_and_filter(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    wb = load_workbook(path)
    assert wb.sheetnames == ["Prospecção", "Secundários", "Relatórios"]
    ws = wb["Prospecção"]
    assert [c.value for c in ws[1]] == list(COLUMNS)
    assert ws.freeze_panes == "A2"
    assert ws.auto_filter.ref == f"A1:X1"

def test_append_leads_skips_existing_keys(tmp_path: Path):
    path = tmp_path / "p.xlsx"
    init_workbook(path)
    lead = {"nome": "Barber", "cidade": "Canoas", "telefone": "(51) 99999-1234"}
    ids1 = append_leads(path, [lead])
    ids2 = append_leads(path, [dict(lead)])
    assert len(ids1) == 1
    assert ids2 == []
    rows = read_rows(path)
    assert len(rows) == 1
    assert rows[0]["Status da prospecção"] == INITIAL_STATUS
```

- [ ] **Step 2: Rodar os testes e confirmar falha**

Run: `python -m pytest tests/test_sheet.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'src.sheet'`

- [ ] **Step 3: Implementar `src/sheet.py`**

`init_workbook`: criar as três abas com as 24 colunas na aba `Prospecção`, congelar `A2` e aplicar filtro `A1:X1`. `read_rows`: dict por linha, pulando cabeçalho e linhas vazias. `append_leads`: ler as chaves existentes nas abas `Prospecção` e `Secundários`, ignorar leads cuja chave já exista ou cuja chave se repita no próprio lote, gerar ID sequencial `P-0001`, preencher `Data da prospecção` com timestamp ISO da execução (data e horário), gravar `Site próprio`, `Situação do site`, pontuação e mensagem recebidas, e forçar `Status da prospecção = INITIAL_STATUS` e deixar `Data do último contato` vazia (`None`), conforme o design — `MISSING` é para dado não encontrado, não para contato ainda não realizado. Leads com `Situação do site` diferente de `SEM SITE` vão para `Secundários`.

- [ ] **Step 4: Rodar os testes e confirmar passagem**

Run: `python -m pytest tests/test_sheet.py -v`
Expected: PASS (2 testes)

---

### Task 6: Pipeline e relatório

**Files:**
- Create: `src/report.py`
- Create: `src/pipeline.py`
- Create: `tests/test_report.py`
- Create: `tests/test_pipeline.py`
- Create: `data/.gitkeep`

**Interfaces:**
- Consumes: `append_leads`/`read_rows` de `src/sheet.py`; `validate_lead`/`normalize_key` de `src/validate.py`; `score_lead`/`classify`/`is_qualified` de `src/scoring.py`; `build_message` de `src/messages.py`.
- Produces: `build_stats(pesquisadas: int, rows: list[dict]) -> dict`, `write_report(path: Path, stats: dict, top: list[dict]) -> None`, `run_pipeline(handoff: Path, workbook: Path, report_dir: Path, now: datetime) -> dict`. O dict de stats tem as chaves `pesquisadas`, `sem_site`, `qualificadas`, `descartadas`, `segmentos`, `cidades`, `media_pontuacao`, `top`.
- Handoff JSON: `{"pesquisadas": int, "leads": [{"nome", "segmento", "cidade", "bairro", "endereco", "telefone", "whatsapp", "instagram", "facebook", "maps_url", "site_proprio", "site_status", "nota", "avaliacoes", "return_potential", "site_confirmado", "contatos", "oportunidade"}]}`. `return_potential` é 30 para segmento de alta prioridade com perfil público ativo, 20 para alta com perfil escasso, 10 para os demais. `contatos` é a lista de canais presentes entre `telefone`, `whatsapp` e `instagram`. `site_confirmado` é `true` somente após as duas verificações.

- [ ] **Step 1: Escrever os testes que falham**

```python
from src.report import build_stats

def test_build_stats_counts_and_average():
    rows = [
        {"Segmento": "barbearia", "Cidade": "Canoas", "Pontuação comercial": 90},
        {"Segmento": "dentista", "Cidade": "Porto Alegre", "Pontuação comercial": 70},
    ]
    stats = build_stats(5, rows)
    assert stats["pesquisadas"] == 5
    assert stats["sem_site"] == 2
    assert stats["qualificadas"] == 2
    assert stats["descartadas"] == 3
    assert stats["media_pontuacao"] == 80
    assert stats["segmentos"] == ["barbearia", "dentista"]
    assert stats["cidades"] == ["Canoas", "Porto Alegre"]
```

```python
from datetime import datetime
from pathlib import Path
from src.pipeline import run_pipeline

def test_pipeline_writes_leads_and_report(tmp_path: Path):
    handoff = tmp_path / "handoff.json"
    handoff.write_text('{"pesquisadas": 1, "leads": [{"nome": "Barber", "segmento": "barbearia", "cidade": "Canoas", "telefone": "51999991234", "avaliacoes": 60, "nota": 4.7, "site_status": "SEM SITE", "site_confirmado": true}]}', encoding="utf-8")
    wb = tmp_path / "p.xlsx"
    result = run_pipeline(handoff, wb, tmp_path / "relatorios", datetime(2026, 11, 29, 8, 0))
    assert result["qualificadas"] == 1
    assert (tmp_path / "relatorios" / "2026-11-29.md").exists()
```

- [ ] **Step 2: Rodar os testes e confirmar falha**

Run: `python -m pytest tests/test_report.py tests/test_pipeline.py -v`
Expected: FAIL com `ModuleNotFoundError`

- [ ] **Step 3: Implementar `src/report.py`**

`build_stats`: calcular contadores do jeito definido no design (`descartadas = pesquisadas - qualificadas`, média só sobre qualificadas, listas únicas de segmentos e cidades, `top` = 3 maiores pontuações). `write_report`: arquivo Markdown com todos os campos exigidos no spec e as 3 melhores com motivo.

- [ ] **Step 4: Implementar `src/pipeline.py`**

`run_pipeline`: garantir que a planilha exista chamando `init_workbook(workbook)` antes de qualquer leitura (a função é idempotente), ler JSON do handoff, validar cada lead, descartar os com erro, montar `evidence` com `return_potential` do handoff, `reviews = avaliacoes`, `rating = nota`, `site_absence_confirmed = site_confirmado`, `contact_channels = contatos` e `has_instagram = "instagram" in contatos`. Calcular pontuação e classificação, gerar mensagem com `build_message(name, segmento, oportunidade)` e mapear os campos do handoff para as colunas da planilha (`nome→Nome da empresa`, `segmento→Segmento`, `cidade→Cidade`, `bairro→Bairro`, `endereco→Endereço completo`, `telefone→Telefone`, `whatsapp→WhatsApp`, `instagram→Instagram`, `facebook→Facebook`, `maps_url→Link do Google Maps`, `site_proprio→Site próprio`, `site_status→Situação do site`, `nota→Nota no Google`, `avaliacoes→Quantidade de avaliações`, `oportunidade→Principal oportunidade identificada`, pontuação→`Pontuação comercial`, classificação→`Classificação da oportunidade`, mensagem→`Mensagem personalizada`, justificativas→`Observações`). Passar apenas os qualificados (`is_qualified`) para `append_leads`, chamar `build_stats` e `write_report` e devolver o dict de stats. Campo `pesquisadas` vem do handoff. Nunca alterar status de linha existente.

Acrescentar em `src/pipeline.py` o entry point `if __name__ == "__main__":` que usa `WORKBOOK`, `HANDOFF` e `REPORT_DIR` de `src/config.py`, chama `run_pipeline` com `datetime.now()` e imprime o dict de stats como JSON no stdout, para `python src/pipeline.py` funcionar como o prompt diário exige.

- [ ] **Step 5: Rodar os testes e confirmar passagem**

Run: `python -m pytest tests/test_report.py tests/test_pipeline.py -v`
Expected: PASS (2 testes)

---

### Task 7: Prompt diário e automation

**Files:**
- Create: `prompts/daily_run.md`
- Create: `tests/test_prompt.py`

**Interfaces:**
- Consumes: caminhos de `src/config.py`.
- Produces: arquivo de prompt lido pela automation; automation ativa no OpenCode.

- [ ] **Step 1: Escrever o teste que falha**

```python
from pathlib import Path

def test_daily_prompt_contains_required_rules():
    text = Path("prompts/daily_run.md").read_text(encoding="utf-8")
    for fragment in ["08h", "10", "SEM SITE", "Aguardando aprovação", "não enviar", "handoff.json", "pipeline.py"]:
        assert fragment in text
```

- [ ] **Step 2: Rodar o teste e confirmar falha**

Run: `python -m pytest tests/test_prompt.py -v`
Expected: FAIL com `FileNotFoundError`

- [ ] **Step 3: Escrever `prompts/daily_run.md`**

Instruções completas para o agente: checar status do navegador; se offline, parar e avisar; ler requisitos e planilha existente; pesquisar por segmento/cidade priorizando alta prioridade; coletar **todos** os campos públicos pedidos no spec (nome, segmento, cidade, bairro, endereço, telefone, WhatsApp, Instagram, Facebook, link do Maps, nota, quantidade de avaliações, site próprio); fazer a segunda verificação do site por nome + telefone + cidade e preencher `site_confirmado`; classificar com as quatro situações do spec; pontuar com a rubrica do design; escrever mensagem com nome e segmento corretos; gravar `data/handoff.json` no schema da Task 6 com `pesquisadas` e `leads`; rodar `python src/pipeline.py`; conferir qualidade; apresentar relatório com top 3; nunca enviar mensagem.

- [ ] **Step 4: Rodar o teste e confirmar passagem**

Run: `python -m pytest tests/test_prompt.py -v`
Expected: PASS (1 teste)

- [ ] **Step 5: Criar a automation**

Chamar `tools.automation.create` com `name: "Prospecção diária de sites"`, `trigger: {type: "cron", cron: "0 8 * * *", tz: "America/Sao_Paulo"}`, `action: {type: "prompt", prompt: "Leia prompts/daily_run.md na raiz do projeto e execute integralmente.", to: {session: "ses_dd8f924a6ffefLYGq05MWGRPIB"}}`.

- [ ] **Step 6: Verificar a automation**

Run: `tools.automation.list()`
Expected: entrada ativa com próxima execução às 08h no fuso `America/Sao_Paulo`.

---

### Task 8: Primeira execução real

**Files:**
- Modify: `data/handoff.json` (gerado pela execução)
- Modify: `prospeccao.xlsx`
- Create: `relatorios/2026-11-29.md`

**Interfaces:**
- Consumes: tudo o que foi construído antes.
- Produces: até 10 leads qualificados na planilha, mensagens prontas e relatório do dia.

- [ ] **Step 1: Checar o navegador**

Run: `tools.browse.status({})`
Expected: `connected: true`. Se `false`, parar, avisar Christiano e não prosseguir com dados inventados.

- [ ] **Step 2: Executar o fluxo de pesquisa**

Seguir `prompts/daily_run.md`: abrir abas do Maps por segmento/cidade, ler os campos públicos, verificar site por segunda fonte, montar o JSON de handoff com no máximo 10 leads qualificados e o total de `pesquisadas`.

- [ ] **Step 3: Rodar o pipeline**

Run: `python src/pipeline.py`
Expected: planilha atualizada e `relatorios/2026-11-29.md` criado, sem erro.

- [ ] **Step 4: Verificar o resultado**

Run: `python -m pytest -v`
Expected: PASS (todos os testes). Conferir na planilha: 24 colunas, telefones no formato, sem duplicatas, status `Aguardando aprovação`, mensagens com nome e segmento corretos.

- [ ] **Step 5: Rodar a suíte completa e entregar**

Run: `python -m pytest -v`
Expected: PASS. Apresentar no chat as 3 melhores oportunidades e o caminho do relatório.
