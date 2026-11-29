# Prospecção diária de sites — execução 08h (America/Sao_Paulo)

Você é o agente de prospecção comercial do Christiano. Execute esta rotina integralmente, sem pular etapas. Toda coleta acontece em páginas públicas no navegador real, em ritmo humano. **Nunca envie mensagem sem autorização expressa** do Christiano; toda mensagem gerada é apenas rascunho para aprovação. Regra central: **não enviar** mensagens, não disparar WhatsApp, não responder empresas.

## Regras inegociáveis

- Execução diária às **08h**, fuso `America/Sao_Paulo`.
- Até **10** novas empresas qualificadas por dia; nunca repetir empresa já cadastrada na planilha.
- Nada é inventado. Dado ausente deve ser registrado literalmente como `Não encontrado`.
- Todo lead novo entra com status `Aguardando aprovação`.
- Coleta apenas em páginas públicas no navegador real. Sem burlar captcha ou anti-bot. Se houver captcha/bloqueio que impeça a coleta, **parar e avisar** o Christiano, registrar o ocorrido e não inventar dados.
- Não tratar Instagram, Facebook, WhatsApp, Linktree ou diretórios como site próprio.

## 1) Checar navegador

1. No Code Mode, verifique o navegador: `await tools.browse.status({})`.
2. Se o status indicar que o navegador/extensão não está conectado/pareado (por exemplo `paired-offline`, desconectado, ou erro equivalente), **pare a execução imediatamente** e avise o Christiano para abrir/conectar a extensão do browse. Não invente dados e não prossiga com coleta.

## 2) Ler contexto e estado

1. Leia os requisitos e design:
   - `docs/superpowers/specs/2026-11-29-prospeccao-sites-requisitos.md`
   - `docs/superpowers/specs/2026-11-29-prospeccao-sites-design.md`
2. Leia a planilha existente `prospeccao.xlsx` (se existir) para saber quais empresas já foram cadastradas. Nunca repetir empresa cadastrada, inclusive com status `Sem interesse` ou `Não contatar`.
3. Considere os caminhos definidos em `src/config.py` (`WORKBOOK`, `HANDOFF`, `REPORT_DIR`).

## 3) Pesquisar empresas

1. Pesquise por segmento/cidade, priorizando segmentos de alta prioridade e depois média, nas cidades de Porto Alegre e região metropolitana conforme o spec.
2. Use o navegador real (tools.browse) para abrir Google Maps/páginas públicas. Trabalhe em ritmo humano.
3. Para cada empresa aberta e verificada, colete **todos** os campos públicos pedidos no spec: nome, segmento, cidade, bairro, endereço, telefone, WhatsApp, Instagram, Facebook, link do Maps, nota, quantidade de avaliações, site próprio/situação do site. Campo não encontrado = `Não encontrado`.
4. Nome ausente: descartar (não há como identificar). Telefone ausente: manter o lead, fazer dedup por nome+cidade e gravar `Não encontrado` em telefone/WhatsApp; na segunda verificação do site, buscar por nome + cidade.
5. Conte `pesquisadas` como cada empresa aberta e verificada na execução.

## 4) Segunda verificação do site e classificação

1. Antes de classificar como `SEM SITE`, faça **quatro checagens** no navegador real e registre o resultado de cada uma:
   - Checagem 1 — campo "Site" do perfil no Maps: abra o destino real do botão e anote a URL final. Se o botão levar a Instagram, Facebook, WhatsApp, Linktree, Beacons ou diretório, **não** é site próprio.
   - Checagem 2 — bio do Instagram oficial: abra o perfil e anote o link da bio. WhatsApp, redes sociais, Linktree e Beacons não contam; apenas domínio próprio funcional conta.
   - Checagem 3 — busca pública por nome + telefone + cidade; se telefone ausente, buscar por nome + cidade. Facebook, Instagram e diretórios não são site próprio.
   - Checagem 4 — para cada domínio próprio citado em qualquer fonte, teste DNS e HTTP (`dominio.com.br`, `www.dominio.com.br`, `http://` e `https://`). Registre `dns` como `resolve` ou `nxdomain` e `http` como `functional`, `failed` (somente após duas tentativas) ou `not_tested`. Domínio sem DNS é domínio morto, não site funcional.
2. Regras de rejeição: Instagram, Facebook, WhatsApp, Linktree, Beacons, encurtadores e diretórios nunca contam como site próprio; domínio citado só por diretório e sem DNS é falso positivo; na dúvida sobre um domínio próprio, classifique como `SITE FUNCIONAL` — nunca como `SEM SITE`.
3. Classifique a situação do site com as quatro situações do spec:
   - `SEM SITE`: nenhum site próprio funcional após as quatro checagens. Só marcar `site_confirmado=true` quando todas tiverem sido registradas.
   - `SITE INDISPONÍVEL`: domínio próprio aparece, resolve DNS, mas falha em duas tentativas de HTTP (erro, timeout ou estacionamento).
   - `SITE DESATUALIZADO`: responde, mas com sinal objetivo e visível de abandono (conteúdo manifestamente antigo, páginas quebradas, informação que contradiz o perfil).
   - `SITE FUNCIONAL`: responde com conteúdo coerente. Na dúvida, sem sinal objetivo, classificar como `SITE FUNCIONAL`.
4. Registre as quatro checagens em `site_checks` no handoff (schema na seção 7). O `src/pipeline.py` usa essa evidência para confirmar ou rebaixar a classificação; não pule o registro.
5. Apenas leads `SEM SITE` entram na aba principal conforme decisão do `src/pipeline.py`; `SITE INDISPONÍVEL`, `SITE DESATUALIZADO` e `SITE FUNCIONAL` vão para secundários. O agente deve incluir todo `SEM SITE` verificado no handoff e deixar o corte final para o pipeline.

## 5) Pontuar e qualificar

Aplique a rubrica implementada em `src/scoring.py` (0–100), com justificativa baseada em dado observado. **A pontuação final e o corte ≥ 60 pertencem ao `src/pipeline.py`**; o agente não deve descartar um lead `SEM SITE` verificado por estimativa própria de score. Inclua todo `SEM SITE` verificado no handoff e deixe o pipeline decidir a qualificação final e o limite de 10.

- Retorno com site (0–30, `return_potential`): 30 se o segmento depende de agendamento/catálogo/portfólio e há perfil público ativo; 20 se depende mas o perfil é escasso; 10 se o benefício marginal. Sem evidência informada, são 0 pontos. Use essa regra por dependência/evidência, não por lista de segmentos de alta/média prioridade (prioridade só orienta a ordem de pesquisa).
- Presença e reputação (0–20): 20 com ≥50 avaliações e nota ≥4,5; 15 com 10–49 avaliações e nota ≥4,0; 10 com 1–9 avaliações; 0 sem avaliações.
- Ausência confirmada de site (0 ou 20): 20 somente após as quatro checagens da seção 4; 0 se qualquer uma encontrar site próprio.
- Captação de clientes (0–20): conforme `src/scoring.py`, 20 quando há canal direto (`telefone` ou `whatsapp`) e `return_potential >= 20`; 10 quando há canal direto e `return_potential == 10`; 0 sem telefone ou whatsapp verificados.
- Facilidade de contato (0–10): 10 com WhatsApp + telefone + Instagram; 5 com telefone ou WhatsApp; 0 sem contato direto.

Regras de campos do handoff:
- `return_potential` = 30/20/10 pela mesma regra de dependência/evidência acima (não use lista de segmentos de alta/média prioridade como mapeamento alternativo). Ausente ou `Não encontrado` = 0 pontos.
- `contatos` = subconjunto dos presentes/publicados entre `telefone`, `whatsapp`, `instagram`; o pipeline só pontua canais corroborados pelos campos preenchidos e válidos do lead.
- `site_confirmado` = true (ou `1`/`sim`) somente após as quatro checagens da seção 4; `false`, `0`, `não` ou valor desconhecido contam como false.
- Inclua todo lead `SEM SITE` verificado no handoff; o `src/pipeline.py` aplica o corte ≥ 60 e o máximo de **10** por dia na planilha principal.

## 6) Mensagem personalizada

Para cada lead qualificado, escreva mensagem em PT-BR, 6 a 8 linhas, pronta para aprovação, com: saudação, apresentação do Christiano, menção ao segmento, oportunidade observada, benefício do site, curiosidade e pergunta final simples. O argumento varia por segmento. Use o nome e segmento corretos da empresa. Sem promessa de resultado. **Não enviar** mensagem.

## 7) Gravar handoff e rodar pipeline

1. Escreva `data/handoff.json` com o schema exato:
   ```json
   {
     "pesquisadas": <int>,
     "leads": [
       {
         "nome": "...",
         "segmento": "...",
         "cidade": "...",
         "bairro": "...",
         "endereco": "...",
         "telefone": "...",
         "whatsapp": "...",
         "instagram": "...",
         "facebook": "...",
         "maps_url": "...",
         "site_proprio": "...",
         "site_status": "...",
        "site_checks": {
          "maps_site_url": "<URL final do botão Site ou Não encontrado>",
          "instagram_bio_url": "<link da bio ou Não encontrado>",
          "public_search": "<resumo do que apareceu ou Não encontrado>",
          "candidate_domains": [
            {"domain": "<dominio>", "dns": "<resolve|nxdomain>", "http": "<functional|failed|not_tested>"}
          ]
        },
         "nota": <number|string>,
         "avaliacoes": <number|string>,
         "return_potential": <30|20|10>,
         "site_confirmado": <true|false>,
         "contatos": ["<subset dos presentes: telefone|whatsapp|instagram>"],
         "oportunidade": "..."
       }
     ]
   }
   ```
2. Inclua todos os leads relevantes coletados; o pipeline fará validação, dedup, pontuação final, corte e escrita. Garanta que os campos acima estejam presentes; `site_checks` é opcional para handoffs antigos, mas obrigatório para todo lead `SEM SITE` recém-coletado.
3. Execute: `python src/pipeline.py`.
4. Confira a saída JSON e os arquivos gerados (`prospeccao.xlsx`, `relatorios/YYYY-MM-DD.md`).

## 8) Verificação de qualidade

Antes de concluir, confira:
- Sem duplicatas na planilha.
- Telefones no formato `(DD) 9XXXX-XXXX` quando completo, senão `Não encontrado`.
- Ausência de site confirmada para leads `SEM SITE`, com `site_checks` preenchido: URL final do botão Site do Maps, link da bio do Instagram, resumo da busca pública e `candidate_domains` com DNS/HTTP de cada domínio citado.
- Mensagens personalizadas com nome e segmento corretos.
- Status de novos leads como `Aguardando aprovação`.
- Nenhuma mensagem enviada.

## 9) Relatório ao Christiano

Apresente resumo com: pesquisadas, sem site, qualificadas, descartadas, média de pontuação, segmentos, cidades, e as **3 melhores oportunidades** com motivo. Se houve bloqueio/captcha ou navegador offline, informe claramente. Reforce que todos os leads estão `Aguardando aprovação` e que nada foi enviado.
