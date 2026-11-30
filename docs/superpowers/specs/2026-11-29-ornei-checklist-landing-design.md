# Design — Checklist de verificação de site + landing da Ornei Cabeleireiros

**Data:** 2026-11-29
**Status:** aprovado pelo Christiano em 2026-11-29 ("aplique esse checklist ao prompts/daily_run.md/pipeline e gere a landing page da Ornei")

## Intenção

A primeira execução classificou a Avenza como `SEM SITE` quando o Instagram oficial trazia um domínio ativo. O Christiano pediu busca mais assertiva e pediu o mesmo teste no segundo lead. A verificação manual da Ornei confirmou ausência de site próprio; agora o critério precisa virar regra executável no prompt e no pipeline, e a Ornei deve receber a landing prevista no pedido original.

## Fase 0 — briefing da Ornei

| # | Pergunta | Resposta com origem |
|---|---|---|
| 1 | Segmento | Salão de beleza; Instagram oficial: cabelos, unhas, massagem e podologia |
| 2 | Público-alvo | Moradores de Novo Hamburgo/RS e região que procuram salão completo; o perfil do Facebook cita atendimento a mulheres, homens e crianças |
| 3 | Objetivo do site | Apresentar serviços e estrutura e facilitar contato/agendamento pelo WhatsApp |
| 4 | Ação esperada | Clique no WhatsApp com mensagem pronta; secundário: ligar e abrir a localização no Maps |
| 5 | Posicionamento | "Um espaço feito para você" (bio do Instagram), salão completo no Centro, com história e estrutura nova |
| 6 | Diferenciais reais | Serviços integrados; atendimento terça a sábado, 08h–20h (bio); estacionamento (legenda de publicação); endereço no Centro (Maps/Instagram/Facebook); WhatsApp ativo |
| 7 | Identidade existente | Sem brandbook. Paleta observada em 4 publicações públicas: creme `#FFEFD8`, quase-preto `#1A1718`, caramelo `#C29179`, blush `#F1DDD6`, rosa pêssego `#F4BDA9`, marrom profundo `#624846` (confiança alta como uso recorrente, baixa como paleta oficial) |
| 8 | Referências | O próprio Instagram e o Facebook da empresa; nenhum site concorrente copiado |
| 9 | Funcionalidades | Navegação, links externos verificáveis, WhatsApp com mensagem, mapa e CTA único de contato; formulário não faz falta para este objetivo |
| 10 | Banco/APIs | Nenhum. Site estático, sem credenciais e sem backend |

Dados divergentes foram descartados: `orneicabeleireiros.com.br` (citado por diretório) não resolve DNS e teve último arquivamento em 2016; endereços antigos em diretórios (R. Lima 244 e R. Cinco de Abril 285) não são usados. Número de avaliações e depoimentos não entram na página: não há autorização para reproduzir avaliações de terceiros.

## Objetivos

- Impedir que link de Instagram/Facebook/WhatsApp/Linktree/Beacons ou domínio morto de diretório seja tratado como site próprio.
- Fazer o pipeline rebaixar `SEM SITE` quando houver evidência de domínio funcional, preservando leads e a meta diária.
- Entregar uma landing responsiva, acessível e com conteúdo rastreável para a Ornei, sem publicar nada.

## Não-objetivos

- Alterar a rotina diária das 08h, o limite de 10 leads, o dedup, a pontuação ou o envio de mensagens.
- Publicar a landing, contratar domínio ou enviar proposta pelo WhatsApp.
- Criar Supabase/painel — não existe infraestrutura dessas no repositório.

## Abordagens consideradas

1. **Só reforçar o prompt (descartada).** Melhora a coleta, mas não impede que um handoff com evidência contraditória entre na planilha.
2. **Prompt + validação determinística no pipeline (escolhida).** O agente registra as evidências da checagem no handoff; o pipeline decide, com regras puras e testáveis, se a ausência permanece confirmada. Compatível com handoffs antigos e com os 24 campos da planilha.
3. **Pipeline fazendo varredura de rede automaticamente (descartada por ora).** Introduzir Dependências de rede e tornar a rotina diária lenta e frágil; a checagem acontece no navegador real, como já exige o spec.

## Decisões de implementação

### Checklist e pipeline

- `prompts/daily_run.md`, seção 4: quatro checagens obrigatórias antes de `SEM SITE` — (1) campo "Site" do Maps e o destino real do botão, (2) link da bio do Instagram oficial, (3) busca pública por nome + telefone + cidade e (4) sondagem de DNS/HTTP de qualquer domínio citado. Regras de rejeição: redes sociais e encurtadores nunca contam; domínio sem DNS conta como morto; na dúvida, classificar como `SITE FUNCIONAL`.
- Novo campo opcional `site_checks` no handoff: `maps_site_url`, `instagram_bio_url`, `public_search`, `candidate_domains` (`[{domain, dns, http}]`). Handoffs sem esse campo continuam funcionando exatamente como hoje.
- Novo módulo `src/site_checks.py`, puro e sem rede: devolve `(confirmado, status, notas)`. Domínio próprio funcional => `SITE FUNCIONAL`; domínio que resolve mas falha em duas tentativas => `SITE INDISPONÍVEL`; redes sociais e domínios `nxdomain` => descontados, ausência permanece confirmada se o agente marcou `site_confirmado=true`.
- `src/pipeline.py` usa o módulo antes da pontuação e acrescenta as notas às `Observações`, sem alterar colunas nem a rubrica.

### Landing

- Stack: HTML5 semântico, CSS moderno em arquivos separados (`tokens.css`, `base.css`, `components.css`, `sections.css`), JavaScript mínimo em `main.js`. Sem build, sem dependências e sem chaves.
- Local: `sites/ornei-cabeleireiros/` (projeto novo, separado do pipeline Python).
- Direção de arte: base creme `#FFF8EE`, tinta `#1A1718`, caramelo `#B4775D` como acento e blush `#F3DED3` em apoio. Títulos `Fraunces` (serifada, calorosa) e corpo `DM Sans`, ambas do Google Fonts com `display=swap`. Espaçamento generoso e assimétrico; sem gradiente roxo, sem glassmorphism, sem fileira de 3 cards, sem emojis como interface e sem animação decorativa.
- Jornada: header → hero com foto da casa e CTA → serviços em lista editorial numerada → história/estrutura em bloco assimétrico → localização e horários → CTA final → footer. Sem depoimentos e sem números não verificáveis.
- Imagens: fotos públicas do próprio Instagram da empresa, baixadas e otimizadas como JPEG em `assets/img/`, com `alt` descritivo. São **provisórias**: o uso definitivo depende de autorização da Ornei, que deve ser registrada antes de qualquer publicação.
- WhatsApp: `https://wa.me/5551981146669?text=...` com mensagem curta em PT-BR sobre agendamento; telefone e Instagram reais como links secundários.
- SEO: `title`, `meta description`, Open Graph básico e `LocalBusiness` JSON-LD apenas com campos verificados (nome, endereço, telefone, horário, mesmo site social). Sem `aggregateRating` e sem canonical, por não haver domínio definido.

## Testes previstos

- `pytest` completo, com testes novos para os quatro cenários do checklist e para compatibilidade com handoffs antigos.
- Landing: abertura em servidor local, verificação de links, console sem erros, snapshot desktop e mobile (375 px), contraste e hierarquia de headings.
- Nada será publicado; a entrega é prévia local.

## Pendências para o Christiano

- Autorizar o uso definitivo das fotos do Instagram antes de publicar.
- Informar o domínio definitivo para ajustar canonical, Open Graph e sitemap.
