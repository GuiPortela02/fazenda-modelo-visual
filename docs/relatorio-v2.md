# Relatório V2: Campo Noturno (projeto 02)

Mesmo modelo, mesmos números e mesmos dados fictícios do projeto 01. Muda só a camada visual: fundo escuro de alto contraste (verde `#3DDC97` para economia, vermelho `#F06449` para estouro, ouro `#F5B83D` para o orçado) e um ou dois visuais animados ("heróis") por página. O resto continua nativo, com o tema escuro.

## Só visuais certificados

| Tipo | Visual | Onde |
|---|---|---|
| HTML Content (edição "Secure", certificada) | HTML e CSS gerados por medida DAX, com `@keyframes` e SVG animado (sem script) | faixa de KPIs (p1), alerta SEM CADASTRO (p2), pílulas de produtividade (p3), decomposição preço x dose (p4), painel do diesel (p5) |
| Deneb (certificado) | Vega-Lite | área acumulada e cascata (p1), barras divergentes (p2), bullet chart e dispersão com pincel (p3), haste e bolinha preço x dose (p4), linhas pago x ANP e barras divergentes (p5) |
| SVG em medida DAX (categoria de dados "URL da imagem") | barras e pílulas dentro de tabela e matriz | p2 a p5 |

Versão opcional com o HTML Content completo (não certificado, permite mais CSS): não feita nesta entrega.

## Medidas novas (pasta "Visual (SVG e HTML)" da tabela `_Medidas`)

SVG: `SVG Desvio % por conta`, `SVG Insumos por ha (barra)`, `SVG Diesel por ha (barra)`, `SVG Preço x dose (pílula)`, `SVG Alerta sem lançamento`.
HTML: `HTML KPI Strip (página 1)`, `HTML Alerta SEM CADASTRO (página 2)`, `HTML Pílulas produtividade (página 3)`, `HTML Decomposição preço x dose (página 4)`, `HTML Painel diesel (página 5)`.
Total: 62 medidas (52 do projeto 01 mais 10). Nenhuma alteração nas 52 originais.

## Como regenerar

Com o Power BI Desktop fechado: `python scripts/relatorio/gerar_relatorio.py`. O script cria o `report.json` (com a lista de visuais certificados), o tema e as páginas. As medidas ficam no modelo (TMDL), as páginas no PBIR.

## Prints

`docs/prints/pagina-1-...` a `pagina-5-...` (captura do Desktop, 100% PBIP, sem .pbix).

## Limites conhecidos

- Os visuais Deneb e HTML Content vêm do AppSource: o Desktop os carrega, mas quem abrir o arquivo precisa de internet na primeira vez (ou os visuais instalados).
- O visual de HTML mostra uma barra de rolagem fina quando o conteúdo passa da altura do contêiner.
- A conferência automática (`conferir_relatorio.py`) lê as medidas dos visuais Deneb e das tabelas; as faixas HTML foram conferidas pelos números impressos (111,41 / 111,69 / −0,28 Mi, 202,8 mil, −2,49 / +1,11 Mi, −0,28 R$/l).

## Acabamento visual (rodada 2)

- Números do Deneb em pt-BR (milhar com ponto, decimal com vírgula) por expressão Vega, em eixos, rótulos e dicas.
- Textos descritivos do dado com acento (o gerador acentua só descrições, nunca códigos, valores ou nomes de cultura). O modelo agora lê `C:\FazendaModeloVisual\data\raw` (atalho para esta pasta).
- P1: faixa sem rolagem e barra Total na cascata. P2: barra SVG em escala fixa de ±5%. P3: gráfico de cultura em Deneb, tabela de talhões sem rolagem horizontal, cores da dispersão com legenda. P4: tabela compacta que cabe inteira. P5: medidor com escala de R$ 0,50 em R$ 0,50 e marca ANP sobre a barra.
