# Publicação no GitHub (rascunho, nada foi publicado)

Este arquivo só prepara a publicação (projeto 02). O repositório continua **local**, sem remoto.

## Sugestões

- **Nome do repositório:** `fazenda-modelo-visual`
- **Visibilidade:** público
- **Descrição curta (GitHub):** Projeto aberto de custos agrícolas em Power BI (PBIP/TMDL): dados fictícios, Power Query, modelo em estrela, DAX e relatório visual com Deneb, HTML Content e SVG (visuais certificados).
- **Topics (8):** `power-bi`, `dax`, `power-query`, `pbip`, `tmdl`, `agronegocio`, `data-modeling`, `portfolio`
- **Licenças:** MIT (código) e CC BY 4.0 (dados e docs), explicadas no README. O GitHub mostra só uma licença na lateral; não é problema.
- **Autoria:** todos os commits estão em nome de Guilherme Portela, com o e-mail noreply do GitHub (`119377580+GuiPortela02@users.noreply.github.com`), para não expor o e-mail pessoal.

## Checklist para publicar (feito por você)

1. Ajuste no GitHub: *Settings > Emails* com **Keep my email addresses private** e **Block command line pushes that expose my email** ligados.
2. Crie o repositório vazio em github.com/new (`fazenda-modelo`, público, **sem** README, .gitignore ou licença, porque o repo local já tem os seus).
3. No terminal, dentro da pasta do repositório:

```powershell
git remote add origin https://github.com/GuiPortela02/fazenda-modelo.git
git branch -M main
git push -u origin main
```

4. Cole a descrição curta e os topics (*About > engrenagem*).
5. Abra a página do repositório e confira:
   - o README renderiza, com as 5 imagens de `docs/prints/`;
   - as tabelas e os links relativos para `docs/` abrem;
   - a lista de commits mostra só "Guilherme Portela".
6. Teste de outra pasta: `git clone` do repo novo, ajuste `pPastaDados` e abra o `FazendaModelo.pbip`.
7. Opcional: fixe o repositório no seu perfil e crie a release `v1.0`.

## Antes do push (já verificado na F6)

- Nenhum caminho pessoal, e-mail, token ou nome de empregador nos arquivos versionados.
- Cache e configuração local do Desktop ficam fora (`.pbi/`, `*.abf`, `*.pbix`).
- Maior arquivo: 1,4 MB (limite combinado: 50 MB).
- Dados 100% fictícios, exceto o diesel da ANP (fonte e data de acesso em `docs/premissas.md`).
