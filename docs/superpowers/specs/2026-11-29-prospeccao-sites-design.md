# Design — Agente de Prospecção Comercial para Criação de Sites

**Data:** 2026-11-29
**Responsável pelo serviço:** Christiano
**Status:** aguardando aprovação

## Intenção e motivo

Christiano oferece criação de sites profissionais e precisa de uma rotina diária que encontre empresas locais com presença digital fraca — especificamente sem site próprio — e transforme isso em uma lista de contatos qualificada, com mensagem de abordagem pronta para aprovação. Hoje não existe nada no diretório de trabalho; a implantação é do zero.

O valor não é a quantidade de empresas encontradas, e sim a qualidade da oportunidade: leads verificáveis, sem duplicatas, com argumento personalizado e rastreáveis até a aprovação do contato.

## Objetivos

- Executar diariamente às 08h no fuso `America/Sao_Paulo`.
- Encontrar até 10 novas empresas qualificadas por execução em Porto Alegre e cidades da região metropolitana listadas no spec.
- Priorizar negócios locais independentes dos segmentos de alta prioridade.
- Coletar: nome, segmento, cidade, bairro, endereço, telefone, WhatsApp, Instagram, Facebook, link do Maps, nota, quantidade de avaliações e situação do site.
- Confirmar a ausência de site com uma segunda verificação (nome + telefone + cidade em pesquisa pública) antes de classificar como `SEM SITE`.
- Calcular pontuação de 0 a 100 pela rubrica do spec e classificar a oportunidade.
- Escrever mensagem individual em PT-BR, pronta para aprovação, sem envio automático.
- Registrar tudo em planilha com as 24 colunas definidas, filtros prontos e status inicial `Aguardando aprovação`.
- Gerar relatório diário com contadores, média de pontuação e as 3 melhores oportunidades.

## Não-objetivos

- Enviar mensagens, disparar WhatsApp ou responder empresas sem autorização expressa.
- Preencher meta com dados inventados ou deduzidos.
- Tratar Instagram, Facebook, WhatsApp, Linktree ou diretórios como site próprio.
- Sobrescrever linhas já cadastradas ou repetir empresas.
- Burlar captcha, anti-bot ou controles de acesso das plataformas.

## Anti-objetivos (o que tornaria isso um fracasso)

- Lista de 10 empresas com telefones errados, sites não verificados ou mensagens genéricas.
- Leads duplicados entre execuções.
- Empresa com site funcional ocupando uma das 10 vagas principais.
- Dado ausente registrado como se fosse um valor real.

## Restrições

- Não há chave da Google Maps Places API nem credenciais de Google Sheets no ambiente. Sem isso, a API oficial e o Sheets ficam de fora nesta primeira versão.
- O Google Maps renderiza conteúdo dinamicamente; alguns campos podem não estar disponíveis na página. Campo não encontrado será gravado literalmente como `Não encontrado`.
- O uso permitido é leitura de páginas públicas no navegador real do usuário, na velocidade de navegação humana, sem evasão de bloqueios. Se aparecer captcha ou bloqueio, a execução para, registra o ocorrido e tenta outra fonte pública; não há laço de repetição.
- Dados comerciais públicos apenas. Nada de dados pessoais além do contato comercial publicado.
- O diretório não é repositório git, então o documento não será commitado.

## Regras operacionais (decisões do designer)

Estas decisões fecham lacunas do spec que não mudam o que foi pedido. Christiano pode corrigir qualquer uma ao aprovar.

1. **Arquivo de requisitos.** O spec original foi transcrito para `docs/superpowers/specs/2026-11-29-prospeccao-sites-requisitos.md`. Cidades, segmentos, colunas, rubrica e status vêm desse arquivo, não de suposição.

2. **Critério para as 10 vagas (decisão minha).** Entra se estiver `SEM SITE` **e** tiver pontuação ≥ 60 (`boa` ou `excelente`). `moderada` (40–59) e abaixo de 40 ficam de fora, honrando o "não priorizar" do spec sem encher a lista de leads fracos.

3. **Rubrica operacional (decisão minha).** Pontos por evidência verificável:
   - Retorno com site (0–30): 30 se o segmento depende de agendamento, catálogo ou portfólio e há perfil público ativo; 20 se depende mas o perfil é escasso; 10 se o benefício é marginal.
   - Presença e reputação (0–20): 20 com ≥ 50 avaliações e nota ≥ 4,5; 15 com 10–49 avaliações e nota ≥ 4,0; 10 com 1–9 avaliações; 0 sem avaliações.
   - Ausência confirmada de site (0 ou 20): 20 após as duas verificações; 0 se qualquer uma encontrar site próprio.
   - Captação de clientes (0–20): 20 com WhatsApp ou telefone publicado e serviço procurado por busca local; 10 com apenas um dos dois; 0 sem contato.
   - Facilidade de contato (0–10): 10 com WhatsApp + telefone + Instagram; 5 com telefone ou WhatsApp; 0 sem contato direto.
   - A justificativa de cada componente vai em `Observações`, com o dado observado.

4. **Campos ausentes (decisão minha).** Nome ausente: descartar, não há como identificar a empresa. Telefone ausente: manter o lead, fazer a segunda verificação com nome + cidade, dedup por nome + cidade e gravar `Não encontrado` em `Telefone` e `WhatsApp`. Nunca preencher com palpite.

5. **Situação do site (decisão minha).** `SITE INDISPONÍVEL`: o domínio aparece no perfil mas falha em duas tentativas (erro HTTP, timeout ou domínio estacionado). `SITE DESATUALIZADO`: responde, mas com sinal objetivo e visível de abandono (conteúdo manifestamente antigo, páginas quebradas ou informação que contradiz o perfil). `SITE FUNCIONAL`: responde com conteúdo coerente. Sem sinal objetivo, classificar como `SITE FUNCIONAL` — na dúvida, não rebaixar.

6. **Ordem de priorização (decisão minha).** Alta prioridade primeiro; se não fecharem 10, completar com média e depois outros. Dentro do mesmo nível, ordenar por pontuação decrescente. O segmento fica na coluna 4.

7. **Ciclo de status (decisão minha).** A planilha é editável por Christiano. O agente só escreve `Aguardando aprovação` em registros novos e nunca altera status de linha existente. Cada execução lê todas as linhas para dedup e ignora as já cadastradas, inclusive `Sem interesse` e `Não contatar`. Se só aparecerem empresas já cadastradas, registrar zero novos leads e dizer isso no relatório.

8. **Contadores do relatório (decisão minha).** `pesquisadas` = empresa aberta e verificada na execução; `sem site` = classificadas `SEM SITE`; `qualificadas` = inseridas na aba `Prospecção`; `descartadas` = pesquisadas − qualificadas; `média de pontuação` = média das qualificadas. Cada empresa conta uma vez.

9. **Risco do navegador (observação).** O navegador pareado estava `paired-offline` quando deste design. Se continuar assim na primeira execução, o agente para, avisa Christiano para abrir a extensão e não inventa dado. A automation permanece agendada e a falha aparece no relatório.

## Abordagens consideradas

**A) Places API + Google Sheets via service account.** Dados estruturados, confiáveis e planilha compartilhável. Descartada agora: exige API key com billing e um JSON de service account com a planilha compartilhada, nenhum dos quais existe no ambiente.

**B) Pesquisa pública no navegador real + planilha local.** Funciona imediatamente, sem credenciais. Cobre nome, endereço, telefone, nota e avaliações conforme aparecem no Maps; exige verificação manual-ish da ausência de site via segunda busca. É mais lenta e mais sujeita a lacunas. **Escolhida.**

**C) Híbrida.** Começar como B e migrar para A quando as credenciais existirem. Na prática é o caminho B com porta aberta; registrada como decisão de migração futura, não como trabalho desta rodada.

A escolha de B foi do usuário ao autorizar a coleta no Maps; a ausência de credenciais remove A. A migração para Sheets fica como C, sem alterar o formato dos dados.

## Decisões de implementação

**Identidade.** Assinatura das mensagens usa `Christiano`. Nenhum nome de empresa ou profissional é inventado.

**Armazenamento.** Planilha local `prospeccao.xlsx` na raiz de `Agente Scrapper Maps`, com as 24 colunas do spec na ordem exigida, primeira linha congelada e filtro automático aplicado. Se a biblioteca para `.xlsx` não estiver disponível, gerar `.csv` compatível como fallback e registrar a troca no relatório. Abas: `Prospecção` (principais), `Secundários` (site desatualizado / indisponível), `Relatórios` (resumo por execução).

**Deduplicação.** Chave normalizada = nome da empresa (sem acentos/pontuação) + telefone + cidade. Antes de inserir, comparar com todas as linhas existentes. Em caso de dúvida, tratar como duplicata e descartar.

**Classificação do site.** `SEM SITE` somente após duas verificações: campo de site do perfil vazio e nenhum site próprio encontrado em busca pública com nome + telefone + cidade. `SITE INDISPONÍVEL`, `SITE DESATUALIZADO` e `SITE FUNCIONAL` vão para a aba `Secundários` e não ocupam as 10 vagas.

**Pontuação.** Rubrica fixa do spec: retorno com site 30, presença e reputação 20, ausência confirmada de site 20, captação de clientes 20, facilidade de contato 10. Toda pontuação recebe justificativa curta na coluna `Observações`, baseada em dado verificado.

**Mensagens.** PT-BR, 6 a 8 linhas, com saudação, apresentação do Christiano, menção ao segmento, oportunidade observada, benefício do site, curiosidade e pergunta final simples. Argumento varia por segmento. Nenhuma promessa de resultado.

**Status.** Todo lead novo entra como `Aguardando aprovação`. A coluna `Data do último contato` fica vazia até o contato real.

**Agendamento.** Automation do OpenCode com cron `0 8 * * *`, timezone `America/Sao_Paulo`, ação do tipo `prompt` direcionada à sessão atual, contendo as instruções completas de execução e as regras de qualidade. Cada execução é independente e lê a planilha existente antes de pesquisar.

**Saída diária.** Além da planilha, um arquivo `relatorios/YYYY-MM-DD.md` com: pesquisadas, sem site, qualificadas, descartadas, segmentos, cidades, média de pontuação, as 3 melhores oportunidades e o motivo de cada uma. Resumo também é exibido na conversa.

**Verificação final.** Antes de concluir: telefones no formato `(DD) 9XXXX-XXXX` quando completo, links respondendo, ausência de site confirmada, sem duplicatas, mensagens personalizadas e gravação confirmada na planilha.

## Entregáveis desta rodada

1. Estrutura da planilha com as 24 colunas, abas e filtros.
2. Primeira execução de prospecção com até 10 empresas qualificadas (ou menos, se o critério não for atendido).
3. Mensagens personalizadas aprováveis.
4. Relatório do dia.
5. Automation ativa para 08h diário.

## O que fica para o implementation plan

Sequência de criação dos arquivos, forma exata de leitura/escrita da planilha, estratégia de consulta por segmento/cidade, orçamento de páginas por execução e o texto completo do prompt da automation.
