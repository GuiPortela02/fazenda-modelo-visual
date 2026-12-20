# Relatório visual (F5)

Relatório para a **diretoria** da Agro Santa Aurora (empresa fictícia). São 5 páginas e cada uma responde a uma pergunta, que vai no título. A história é contada pelos **desvios** (realizado − orçado). Cada página tem de 4 a 6 visuais de dados, além do título, do seletor de safra e do rodapé.

Todos os números são **fictícios**. O único dado público real é o preço médio do diesel S10 em MT (ANP).

| Página | Pergunta (título) | Visuais de dados | Print |
|---|---|---|---|
| 1. Visão executiva | A safra está dentro do orçado? | 4 cartões, acumulado da safra (realizado × orçado × safra anterior), cascata do desvio por grupo de contas | [p1](prints/p1-visao-executiva.png) |
| 2. Contas e centros de custo | Quais contas e centros de custo explicam o desvio? | matriz grupo > subgrupo > conta, desvio por subgrupo, cartão SEM CADASTRO, desvio por centro de custo | [p2](prints/p2-contas-e-centros-de-custo.png) |
| 3. Custo por hectare | Quanto custa cada hectare, por cultura, fazenda e talhão? | R$/ha por cultura (realizado × orçado), R$/ha por fazenda, produtividade e custo por saca, tabela por talhão, dispersão insumo/ha × sc/ha (soja) | [p3](prints/p3-custo-por-hectare.png) |
| 4. Preço × quantidade | O desvio dos insumos veio do preço ou da dose? | 4 cartões (orçado, comprado, efeito preço, efeito quantidade), efeitos por categoria, tabela por insumo | [p4](prints/p4-preco-x-quantidade.png) |
| 5. Insumos e combustível | Compramos diesel e insumos melhor que o previsto? | 3 cartões de diesel, R$/l pago × ANP por safra, insumos por categoria, efeito preço por insumo | [p5](prints/p5-insumos-e-diesel.png) |

## Regras seguidas

- **Só medidas da `_Medidas`.** Nenhum visual usa coluna numérica agregada direto. As colunas das dimensões entram só como eixo, linha ou filtro.
- **Orçado nunca no grão diário.** O orçado aparece por safra, por mês (acumulado da página 1) ou por conta, centro de custo, cultura ou insumo. Nenhum visual usa a data como eixo.
- **SEM CADASTRO à mostra.** A página 2 tem um cartão só para os lançamentos em centro de custo sem cadastro, que também aparecem como barra no gráfico por centro de custo. Em 2025/26 são R$ 202,8 mil. Esse valor não tem orçado, então todo ele vira desvio até alguém reclassificar.
- **Meses fechados.** Os cartões e tabelas de desvio usam as medidas "(meses fechados)", que cortam o orçado no último mês com realizado (nov/2026).
- **Safra padrão 2025/26.** É a última safra fechada. O seletor (sincronizado nas 5 páginas) mostra 2024/25, 2025/26 e 2026/27; 2022/23 e 2023/24 ficam fora por um filtro do relatório, porque só existem no calendário, sem lançamentos.

## Decisões de desenho

- **Cor de sinal fixa no relatório todo.** Vermelho (`#C8402F`) é gasto acima do orçado e verde (`#177A4B`) é abaixo, em cartões, barras e tabelas. Na página 5, o cartão "pago − ANP" segue a mesma lógica: negativo (pagou menos que a bomba) é verde.
- **Diesel por safra, não por mês.** Em junho de 2025/26 o R$/l mensal sai distorcido (R$ 36,44/l), porque o mês tem só 174,6 litros apontados contra o valor lançado no ERP. Na safra inteira essa diferença de mês se dilui. Por isso o gráfico da página 5 compara pago × ANP por safra e **ignora o seletor** (interação "NoFilter"), para mostrar a tendência das três safras.
- **Não existe custo por talhão no ERP.** O realizado vem por conta e centro de custo. A tabela por talhão da página 3 usa só o que é apontado no talhão: insumos (movimentação de estoque) e diesel (apontamentos de máquina). O subtítulo explica isso.
- **Rótulos fora da barra** (`labelPosition = OutsideEnd`), porque dentro de barras escuras o texto ficava ilegível.
- **Nomes longos no eixo**: `maxMarginFactor` de 40 a 50% nos gráficos de barra por conta, centro de custo, fazenda e insumo, para não cortar o nome.
- **Rodapé em toda página:** "Dados fictícios ilustrativos (só o preço do diesel ANP é dado público real) · Meses fechados até nov/2026 · Desvio = realizado − orçado · Guilherme Portela · Dados no Agro".

## Tema (identidade visual)

Arquivo: `FazendaModelo.Report/StaticResources/RegisteredResources/DadosNoAgro_SoloESinal.json` ("Dados no Agro - Solo e Sinal"), feito a partir do guia de marca do projeto Dados no Agro.

| Papel | Cor | Contraste no branco | Observação |
|---|---|---|---|
| Verde escuro (títulos, texto forte) | `#143D2B` | 12,1:1 | do guia |
| Verde médio (série principal) | `#1B5E3F` | 7,7:1 | do guia |
| Dourado (série de comparação) | `#A87C12` | 3,8:1 | **ajustado**: o dourado do guia (`#E8B93A`) tem só 1,8:1 no branco |
| Verde "bom" (abaixo do orçado) | `#177A4B` | 5,4:1 | **ajustado**: o verde do guia (`#1B8A55`) tem 4,4:1, abaixo do mínimo de 4,5:1 para texto |
| Vermelho "ruim" (acima do orçado) | `#C8402F` | 5,0:1 | do guia ("Negativo / desvio") |
| Cinza (referência, ANP) | `#7D8B83` | 3,6:1 | o guia não tem cinza neutro para série de comparação; escolhido um cinza esverdeado sóbrio, usado só em barras |
| Texto de apoio | `#4B5C53` | 7,1:1 | |
| Fundo da página | `#F4F1EA` (creme) | | cartões brancos com borda `#DCD6C8` e cantos de 8 px |

Fontes: Segoe UI Black na pergunta do título, Segoe UI Semibold nos títulos dos visuais, Segoe UI no resto. São fontes do Windows, que o Power BI tem sem instalar nada. O guia é feito para posts (fundo escuro ou creme). Onde ele não cobre o Power BI (cinza de comparação, cabeçalho e listras de tabela, seletor), foi escolhida a opção mais sóbria dentro da mesma paleta.

## Como o relatório é gerado

O relatório está no formato PBIR (uma pasta por página e um `visual.json` por visual). Ele é escrito por um script, para ficar revisável no git:

```
# feche o Power BI Desktop antes: ele só lê os arquivos do relatório ao abrir
python scripts/relatorio/gerar_relatorio.py            # todas as páginas
python scripts/relatorio/gerar_relatorio.py --paginas 2,5
```

Depois abra `FazendaModelo.pbip` de novo. Os dados não precisam de nova carga.

Para refazer os prints (com o Desktop aberto na página desejada):

```
powershell -File scripts/relatorio/capturar.ps1 -Saida "$env:TEMP\tela.png"
python scripts/relatorio/recortar.py "$env:TEMP\tela.png" docs/prints/p1-visao-executiva.png
```

`recortar.py` corta só a área do relatório (o fundo creme), sem a barra de título nem os painéis do Desktop.

## Conferência dos números

Ver [validação-f5.md](validacao-f5.md): o script lê os `visual.json`, monta a mesma consulta de cada cartão, tabela e gráfico e compara o resultado com as tabelas da [validação da F4](validacao-f4.md).
