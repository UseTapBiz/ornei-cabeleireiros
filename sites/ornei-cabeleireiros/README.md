# Ornei Cabeleireiros — landing

Landing estática, sem build, sem backend e sem credenciais. Publicada na Cloudflare Pages (plano Free) em `https://ornei-cabeleireiros.pages.dev/`, a partir da branch `master` do repositório `UseTapBiz/ornei-cabeleireiros`.

## Como abrir

Na raiz do repositório:

```bash
python -m http.server 8765 --directory sites/ornei-cabeleireiros
```

Acesse `http://localhost:8765`.

## Estrutura

- `index.html` — conteúdo, metadados, Open Graph e `LocalBusiness` JSON-LD.
- `assets/css/tokens.css` — paleta, tipografia e escalas.
- `assets/css/base.css` — reset e estilos base.
- `assets/css/components.css` — botões, navegação e lista de serviços.
- `assets/css/sections.css` — layout das seções e responsividade.
- `assets/js/main.js` — menu mobile e ano do rodapé.
- `assets/img/` — quatro fotos públicas do Instagram da Ornei, redimensionadas para no máximo 1400 px.

## Fatos usados e origem

| Dado | Origem |
|---|---|
| Nome, segmento e endereço (Rua Côrte Real, 128 — Centro, Novo Hamburgo/RS) | Perfil da empresa no Google Maps e bio do Instagram |
| WhatsApp `(51) 98114-6669` | Bio do Instagram da Ornei |
| Horário: terça a sábado, 8h–20h | Bio do Instagram da Ornei |
| Serviços: cabelos, unhas, massagem, podologia, mechas/cor, produções, protocolo facial, depilações | Bio e publicações públicas do Instagram |
| "Um espaço feito para você" | Bio do Instagram |
| "Preparamos uma nova Casa, mas, com a mesma ESSÊNCIA! Venha nos visitar!" e estacionamento por conta da casa | Publicação pública no Instagram |
| "Há mais de 31 anos, com você" | Publicação pública no Instagram |
| Facebook `NHBeautyByOrnei` | Página pública da empresa no Facebook |
| Link "Ver no Google Maps" | URL do perfil da Ornei registrada no handoff da prospecção |

Não há números de avaliações, depoimentos, clientes ou resultados na página. Endereços divergentes encontrados em diretórios antigos foram descartados.

## Imagens — uso provisório

As fotos vêm do perfil público `https://www.instagram.com/orneicabeleireiros/` e foram identificadas pelos IDs de mídia e legendas abaixo. O dono das URLs assinadas pelo Instagram pode expirar; as cópias locais são as usadas na prévia.

| Arquivo | ID da mídia | Legenda/`alt` publicado |
|---|---|---|
| `nova-casa.jpg` | `682042121` | "Preparamos uma nova Casa, mas, com a mesma ESSÊNCIA! Venha nos visitar!" |
| `historia-31-anos.jpg` | `673804957` | "Há mais de 31 anos, com você" |
| `publicacao-ornei.jpg` | `656395150` | Sem legenda descritiva; `alt` automático do Instagram |
| `vitrine-ornei.jpg` | `801580866` | `alt` automático do Instagram descrevendo possível imagem de vitrine |

**Autorização:** o uso destas fotos foi autorizado pelo responsável pelo projeto em 29/11/2026, conforme confirmado ao agente. A substituição por material enviado pelo salão continua preferível.

## Configuração do deploy

| Campo | Valor |
|---|---|
| Plataforma | Cloudflare Pages — Free |
| Repositório | `UseTapBiz/ornei-cabeleireiros` |
| Branch de produção | `master` |
| Preset da estrutura | Nenhum |
| Comando da build | vazio |
| Diretório de saída da build | `sites/ornei-cabeleireiros` |
| URL pública | `https://ornei-cabeleireiros.pages.dev/` |

O GitHub App da Cloudflare recebeu acesso somente a este repositório.

## Pendências

- Domínio definitivo para ajustar `og:image`, canonical e sitemap.
- Revisão final do texto pela empresa.
