# Site do paper BTC-2140

Site estático (HTML + CSS + JS, sem dependências externas) do documento de trabalho
"Segurança do Bitcoin sem emissão" (v2.0, 22/12/2026).

## Arquivos
- index.html – o artigo completo, com 3 calculadoras interativas
- style.css, app.js – estilo (claro/escuro automático) e calculadoras
- assets/ – as 7 figuras do paper
- Bitcoin_pos2140_paper_consolidado.pdf – COLOQUE AQUI o PDF para o botão "Baixar o PDF" funcionar

## Publicar no GitHub Pages
1. No repositório ScorpionCodeBr/BTC-2140, crie a pasta `docs/` e copie para ela todo o conteúdo desta pasta (inclusive o PDF).
2. Settings → Pages → Source: "Deploy from a branch" → Branch `main`, pasta `/docs` → Save.
3. Em 1–2 minutos o site fica em https://scorpioncodebr.github.io/BTC-2140/

Pela linha de comando:
    git clone https://github.com/ScorpionCodeBr/BTC-2140.git
    cd BTC-2140 && mkdir -p docs && cp -r /caminho/para/site/* /caminho/para/site/.nojekyll docs/
    git add docs && git commit -m "Site do paper" && git push

Alternativas sem Git: Netlify Drop (arrastar a pasta) ou Cloudflare Pages.
