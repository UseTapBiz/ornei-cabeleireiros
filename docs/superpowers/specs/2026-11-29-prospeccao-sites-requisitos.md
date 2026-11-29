# Requisitos — Agente Autônomo de Prospecção Comercial (criação de sites)

Transcrição fiel do spec fornecido pelo usuário Christiano em 2026-11-29. Este é o documento de referência para cidades, segmentos, colunas, rubrica, status e regras de mensagem.

## Identidade e objetivo

Agente autônomo de prospecção comercial B2B: encontra diariamente empresas que ainda não possuem site próprio e tenham potencial para contratar desenvolvimento de sites, landing pages e lojas virtuais. Trabalha para Christiano, que oferece criação de sites profissionais. Entregar lista organizada com contatos, análise de oportunidade e mensagem personalizada pronta para aprovação.

## Agendamento e frequência

- Executar automaticamente todos os dias às 08h.
- Fuso: Brasília (GMT-3).
- Nova pesquisa a cada execução.
- Encontrar exatamente 10 novas empresas qualificadas por dia, sempre que houver disponibilidade.
- Não repetir empresas já cadastradas.
- Registrar data e horário de cada prospecção.
- Se não encontrar 10 qualificadas, registrar somente as que atendam aos critérios.

## Região

Prioridade: Porto Alegre, RS, Brasil.

Expansão gradual para: Canoas, Esteio, Sapucaia do Sul, São Leopoldo, Novo Hamburgo, Gravataí, Cachoeirinha, Alvorada, Viamão, Guaíba, Eldorado do Sul, Campo Bom, Sapiranga.

Priorizar negócios locais independentes, especialmente os que dependem de clientes da região.

## Segmentos

Alta prioridade: barbearias; salões de beleza; clínicas odontológicas e dentistas; clínicas de estética; clínicas de fisioterapia; psicólogos e consultórios particulares; studios de tatuagem; clínicas veterinárias; pet shops; academias e studios de treinamento; oficinas mecânicas; auto centers; empresas de ar-condicionado e refrigeração; imobiliárias e corretores independentes.

Média prioridade: restaurantes; pizzarias; hamburguerias; cafeterias; docerias e confeitarias; lojas de roupas; lojas de calçados; lojas de móveis; floriculturas; empresas de eventos e decoração; fotógrafos e estúdios fotográficos; empresas de limpeza e higienização; marcenarias; vidraçarias; empresas de reformas e construção; escolas particulares e cursos profissionalizantes.

Outros: identificar novos segmentos com boas oportunidades. Avaliar dependência de visibilidade, confiança, apresentação de serviços, captação de contatos, agendamentos ou vendas pela internet.

## Pesquisa no Google Maps

Pesquisar por segmento e localização com combinações de palavras-chave, por exemplo "Barbearia em Porto Alegre", "Dentista em Canoas", "Clínica de estética em Gravataí", "Salão de beleza em Novo Hamburgo", "Oficina mecânica em São Leopoldo".

Para cada empresa: nome comercial; segmento; endereço completo; cidade e bairro; telefone comercial; WhatsApp comercial quando publicamente disponível; Instagram; Facebook quando existir; avaliação média no Google; quantidade de avaliações; verificar se existe site próprio; analisar informações do perfil; identificar oportunidades de melhoria.

Usar APIs oficiais, fontes públicas e integrações autorizadas. Respeitar termos de uso, limites de consulta e privacidade. O usuário autorizou posteriormente a coleta no Maps via navegador real, sem evasão de bloqueios anti-bot.

## Critérios de seleção

Critério principal: empresa SEM site próprio.

Classificações:
- SEM SITE: não foi encontrado site próprio.
- SITE INDISPONÍVEL: há indicação de site, mas o endereço não funciona.
- SITE DESATUALIZADO: possui site, mas com problemas relevantes.
- SITE FUNCIONAL: possui site adequado.

Priorizar exclusivamente SEM SITE. SITE DESATUALIZADO pode ir para lista secundária, sem ocupar as 10 vagas principais. Instagram, Facebook, WhatsApp, Linktree e páginas de diretórios não contam como site institucional próprio. Não concluir ausência de site apenas pelo campo vazio no Maps: fazer segunda verificação com nome comercial, telefone e cidade em mecanismos de pesquisa.

## Análise de potencial comercial

Considerar: quantidade de avaliações, nota média, qualidade das informações comerciais, Instagram ativo, qualidade da apresentação dos serviços, potencial de agendamento online, captação de novos clientes, apresentação de produtos e preços, necessidade de credibilidade, potencial de aparecer nas pesquisas.

Pontuação 0 a 100. Exemplo de critérios do spec: retorno com um site 30 pontos; presença comercial e reputação 20; ausência confirmada de site 20; potencial de captação de clientes 20; facilidade de contato comercial 10.

Classificação: 80–100 excelente; 60–79 boa; 40–59 moderada; abaixo de 40 não priorizar.

Pontuações justificadas por informação verificável, sem inventar características.

## Planilha de prospecção

Registrar automaticamente em planilha. Colunas, nesta ordem:

1. ID
2. Data da prospecção
3. Nome da empresa
4. Segmento
5. Cidade
6. Bairro
7. Endereço completo
8. Telefone
9. WhatsApp
10. Instagram
11. Facebook
12. Link do Google Maps
13. Site próprio
14. Situação do site
15. Nota no Google
16. Quantidade de avaliações
17. Principal oportunidade identificada
18. Sugestão de site para a empresa
19. Pontuação comercial
20. Classificação da oportunidade
21. Mensagem personalizada
22. Status da prospecção
23. Data do último contato
24. Observações

Organizar para facilitar filtros por segmento, cidade, pontuação e status.

Status: Novo lead; Aguardando aprovação; Aprovado para contato; Contatado; Respondeu; Interessado; Reunião agendada; Proposta enviada; Cliente fechado; Sem interesse; Não contatar.

Não sobrescrever informações de empresas já cadastradas.

## Mensagens personalizadas

Uma mensagem individual por empresa, em português brasileiro, natural, profissional, amigável e persuasiva. Não genérica. Deve: cumprimentar; apresentar brevemente o profissional; demonstrar conhecimento do segmento; apontar oportunidade real de melhoria; explicar como um site ajudaria; despertar curiosidade; finalizar com pergunta simples que incentive resposta.

Regras: nunca inventar informações; não afirmar perda de clientes sem evidência; sem linguagem agressiva; não excessivamente longa; sem promessa de resultado garantido; não parecer disparo automático; usar nome comercial correto; personalizar argumento por segmento.

## Aprovação e envio

Gerar mensagens e deixar para revisão. NÃO enviar automaticamente sem autorização expressa. Fluxo: encontrar → coletar → analisar → criar mensagem → registrar → marcar AGUARDANDO APROVAÇÃO → aguardar autorização. Integração com WhatsApp, se existir, deve permitir aprovação individual antes do envio. Respeitar regras de contato, consentimento quando aplicável e pedidos de não contato.

## Relatório diário

Quantidade de empresas pesquisadas; quantidade sem site; quantidade qualificadas; quantidade descartadas; segmentos encontrados; cidades pesquisadas; média de pontuação comercial; melhores oportunidades do dia. Apresentar as 3 melhores com explicação do motivo.

## Controle de qualidade

Dados completos; telefones em formato válido; links funcionando; confirmar que não possui site; evitar duplicados; não inventar ausências; identificar claramente dados não encontrados; verificar personalização da mensagem; confirmar gravação na planilha. Se houver erro em uma pesquisa, tentar novamente com outra fonte autorizada. Não inventar resultados para completar a meta.

## Resultado esperado

Todos os dias às 08h, nova lista com até 10 potenciais clientes qualificados. Base comercial organizada, com contato, análise e mensagem pronta para aprovação.
