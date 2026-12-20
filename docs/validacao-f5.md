# Validação da F5 (relatório visual)

**Resultado: TUDO OK.** Executado em 20/12/2026 com Power BI Desktop 2.155.756.0, com `FazendaModelo.pbip` reaberto a partir dos arquivos gerados por `scripts/relatorio/gerar_relatorio.py`.

| Verificação | Script | Resultado |
|---|---|---|
| Números dos cartões, totais de tabelas e somas dos gráficos × tabelas da [validação da F4](validacao-f4.md) | `rodar_consultas.ps1` + `conferir_relatorio.py` | **106 de 106 OK** (27 visuais lidos, 70 consultas, 3 safras) |
| Modelo (relacionamentos, ambiguidade, chaves, propagação, totais) | `validar_modelo.ps1` | **73 de 73 OK** (a F5 não mexe no modelo) |
| Conferência visual | prints em `docs/prints/` | 5 páginas sem erro de visual, rótulo cortado ou campo quebrado |

Conferências por página:

| Página | Conferências OK |
|---|---|
| 1. Visão executiva | 15 |
| 2. Contas e centros de custo | 21 |
| 3. Custo por hectare | 16 |
| 4. Preço × quantidade | 27 |
| 5. Insumos e combustível | 27 |

## Como a conferência funciona

1. `conferir_relatorio.py` lê cada `visual.json` do relatório e descobre as medidas, o eixo e os filtros do visual (o filtro de safra do seletor e os filtros do próprio visual, como "Soja" ou "SEM CADASTRO").
2. Para cada safra (2024/25, 2025/26 e 2026/27), monta a consulta DAX equivalente (`SUMMARIZECOLUMNS` + `TREATAS`) e roda no modelo aberto, só leitura, com `rodar_consultas.ps1`.
3. Compara com a referência:
   - **Cartões, tabelas e matrizes:** o total da safra.
   - **Gráficos com eixo de categoria:** a soma das barras, para as medidas que somam (R$). Isso pega barra faltando ou filtro a mais.
   - **Gráficos por cultura** (página 3): o valor de cada cultura.
   - **Gráfico de diesel por safra** (página 5): o valor de cada safra, sem o filtro do seletor, porque o gráfico o ignora.
   - **Cartão SEM CADASTRO:** não está na F4, então é conferido contra o gabarito. A conta soma `docs/gabarito/realizado_limpo.csv` e os erros injetados `cc_sem_cadastro` que continuam sem cadastro depois da mesma normalização do Power Query (maiúsculas, espaço vira hífen, `F01` vira `FZ01`). Os valores são R$ 108.543,12, R$ 202.763,72 e R$ 2.418,73.
4. Tolerância: meia unidade da última casa mostrada na referência (ex.: R$ 0,005 para valores em reais com centavos, 0,05 para sc/ha com uma casa).

Sem número de referência na F4, e por isso fora desta conta (a lista completa está no fim): área plantada, insumos por ha e diesel por ha (tabela por talhão e dispersão da página 3), e R$/ha e produtividade de 2026/27 (safra em andamento, sem colheita). A área de 2025/26 mostrada no print (12.000,0 ha de soja e 8.777,8 ha de milho) bate com [medidas.md](medidas.md).

Para repetir (com `FazendaModelo.pbip` aberto no Desktop e dados carregados):

```
python scripts/validacao/conferir_relatorio.py --md "$env:TEMP\conferencia_f5.md"
powershell -File scripts/validacao/validar_modelo.ps1
```

## Resultado detalhado

Valores em formato de máquina (ponto decimal), direto do script.

| Consulta | Medida | Safra/chave | Resultado | Relatório | Referência | Origem |
|---|---|---|---|---|---|---|
| p1_visao_executiva/card_1 · 2024/25 · total | Realizado (meses fechados) | 2024/25 | OK | 110,986,134.2400 | 110,986,134.2400 | F4 |
| p1_visao_executiva/card_1 · 2025/26 · total | Realizado (meses fechados) | 2025/26 | OK | 111,412,524.9800 | 111,412,524.9800 | F4 |
| p1_visao_executiva/card_1 · 2026/27 · total | Realizado (meses fechados) | 2026/27 | OK | 39,422,622.0000 | 39,422,622.0000 | F4 |
| p1_visao_executiva/card_2 · 2024/25 · total | Orçado (meses fechados) | 2024/25 | OK | 107,047,178.8400 | 107,047,178.8400 | F4 |
| p1_visao_executiva/card_2 · 2025/26 · total | Orçado (meses fechados) | 2025/26 | OK | 111,691,302.5400 | 111,691,302.5400 | F4 |
| p1_visao_executiva/card_2 · 2026/27 · total | Orçado (meses fechados) | 2026/27 | OK | 38,029,962.7600 | 38,029,962.7600 | F4 |
| p1_visao_executiva/card_3 · 2024/25 · total | Desvio R$ | 2024/25 | OK | 3,938,955.4000 | 3,938,955.4000 | F4 |
| p1_visao_executiva/card_3 · 2025/26 · total | Desvio R$ | 2025/26 | OK | -278,777.5600 | -278,777.5600 | F4 |
| p1_visao_executiva/card_3 · 2026/27 · total | Desvio R$ | 2026/27 | OK | 1,392,659.2400 | 1,392,659.2400 | F4 |
| p1_visao_executiva/card_4 · 2024/25 · total | Desvio % | 2024/25 | OK | 3.6796 | 3.7000 | F4 |
| p1_visao_executiva/card_4 · 2025/26 · total | Desvio % | 2025/26 | OK | -0.2496 | -0.2000 | F4 |
| p1_visao_executiva/card_4 · 2026/27 · total | Desvio % | 2026/27 | OK | 3.6620 | 3.7000 | F4 |
| p1_visao_executiva/desvio_grupo · 2024/25 · soma | Desvio R$ | 2024/25 | OK | 3,938,955.4000 | 3,938,955.4000 | F4 |
| p1_visao_executiva/desvio_grupo · 2025/26 · soma | Desvio R$ | 2025/26 | OK | -278,777.5600 | -278,777.5600 | F4 |
| p1_visao_executiva/desvio_grupo · 2026/27 · soma | Desvio R$ | 2026/27 | OK | 1,392,659.2400 | 1,392,659.2400 | F4 |
| p2_contas_cc/card_sem_cadastro · 2024/25 · total | Realizado (meses fechados) | 2024/25 | OK | 108,543.1200 | 108,543.1200 | gabarito (realizado_limpo + erros_injetados) |
| p2_contas_cc/card_sem_cadastro · 2025/26 · total | Realizado (meses fechados) | 2025/26 | OK | 202,763.7200 | 202,763.7200 | gabarito (realizado_limpo + erros_injetados) |
| p2_contas_cc/card_sem_cadastro · 2026/27 · total | Realizado (meses fechados) | 2026/27 | OK | 2,418.7300 | 2,418.7300 | gabarito (realizado_limpo + erros_injetados) |
| p2_contas_cc/desvio_cc · 2024/25 · soma | Desvio R$ | 2024/25 | OK | 3,938,955.4000 | 3,938,955.4000 | F4 |
| p2_contas_cc/desvio_cc · 2025/26 · soma | Desvio R$ | 2025/26 | OK | -278,777.5600 | -278,777.5600 | F4 |
| p2_contas_cc/desvio_cc · 2026/27 · soma | Desvio R$ | 2026/27 | OK | 1,392,659.2400 | 1,392,659.2400 | F4 |
| p2_contas_cc/desvio_subgrupo · 2024/25 · soma | Desvio R$ | 2024/25 | OK | 3,938,955.4000 | 3,938,955.4000 | F4 |
| p2_contas_cc/desvio_subgrupo · 2025/26 · soma | Desvio R$ | 2025/26 | OK | -278,777.5600 | -278,777.5600 | F4 |
| p2_contas_cc/desvio_subgrupo · 2026/27 · soma | Desvio R$ | 2026/27 | OK | 1,392,659.2400 | 1,392,659.2400 | F4 |
| p2_contas_cc/matriz_contas · 2024/25 · total | Realizado (meses fechados) | 2024/25 | OK | 110,986,134.2400 | 110,986,134.2400 | F4 |
| p2_contas_cc/matriz_contas · 2024/25 · total | Orçado (meses fechados) | 2024/25 | OK | 107,047,178.8400 | 107,047,178.8400 | F4 |
| p2_contas_cc/matriz_contas · 2024/25 · total | Desvio R$ | 2024/25 | OK | 3,938,955.4000 | 3,938,955.4000 | F4 |
| p2_contas_cc/matriz_contas · 2024/25 · total | Desvio % | 2024/25 | OK | 3.6796 | 3.7000 | F4 |
| p2_contas_cc/matriz_contas · 2025/26 · total | Realizado (meses fechados) | 2025/26 | OK | 111,412,524.9800 | 111,412,524.9800 | F4 |
| p2_contas_cc/matriz_contas · 2025/26 · total | Orçado (meses fechados) | 2025/26 | OK | 111,691,302.5400 | 111,691,302.5400 | F4 |
| p2_contas_cc/matriz_contas · 2025/26 · total | Desvio R$ | 2025/26 | OK | -278,777.5600 | -278,777.5600 | F4 |
| p2_contas_cc/matriz_contas · 2025/26 · total | Desvio % | 2025/26 | OK | -0.2496 | -0.2000 | F4 |
| p2_contas_cc/matriz_contas · 2026/27 · total | Realizado (meses fechados) | 2026/27 | OK | 39,422,622.0000 | 39,422,622.0000 | F4 |
| p2_contas_cc/matriz_contas · 2026/27 · total | Orçado (meses fechados) | 2026/27 | OK | 38,029,962.7600 | 38,029,962.7600 | F4 |
| p2_contas_cc/matriz_contas · 2026/27 · total | Desvio R$ | 2026/27 | OK | 1,392,659.2400 | 1,392,659.2400 | F4 |
| p2_contas_cc/matriz_contas · 2026/27 · total | Desvio % | 2026/27 | OK | 3.6620 | 3.7000 | F4 |
| p3_custo_ha/ha_cultura · 2024/25 · cultura | Realizado com rateio por ha | Soja | OK | 5,844.7542 | 5,844.7500 | F4 |
| p3_custo_ha/ha_cultura · 2024/25 · cultura | Orçado com rateio por ha | Soja | OK | 5,634.4942 | 5,634.4900 | F4 |
| p3_custo_ha/ha_cultura · 2024/25 · cultura | Realizado com rateio por ha | Milho 2a safra | OK | 4,641.3157 | 4,641.3200 | F4 |
| p3_custo_ha/ha_cultura · 2024/25 · cultura | Orçado com rateio por ha | Milho 2a safra | OK | 4,492.3841 | 4,492.3800 | F4 |
| p3_custo_ha/ha_cultura · 2025/26 · cultura | Realizado com rateio por ha | Soja | OK | 5,838.4915 | 5,838.4900 | F4 |
| p3_custo_ha/ha_cultura · 2025/26 · cultura | Orçado com rateio por ha | Soja | OK | 5,875.7667 | 5,875.7700 | F4 |
| p3_custo_ha/ha_cultura · 2025/26 · cultura | Realizado com rateio por ha | Milho 2a safra | OK | 4,687.7194 | 4,687.7200 | F4 |
| p3_custo_ha/ha_cultura · 2025/26 · cultura | Orçado com rateio por ha | Milho 2a safra | OK | 4,691.6200 | 4,691.6200 | F4 |
| p3_custo_ha/tabela_cultura · 2024/25 · cultura | Produtividade realizada (sc/ha) | Soja | OK | 64.2407 | 64.2000 | F4 |
| p3_custo_ha/tabela_cultura · 2024/25 · cultura | Custo total por saca (com rateio) | Soja | OK | 90.9822 | 90.9800 | F4 |
| p3_custo_ha/tabela_cultura · 2024/25 · cultura | Produtividade realizada (sc/ha) | Milho 2a safra | OK | 111.8239 | 111.8000 | F4 |
| p3_custo_ha/tabela_cultura · 2024/25 · cultura | Custo total por saca (com rateio) | Milho 2a safra | OK | 41.5056 | 41.5100 | F4 |
| p3_custo_ha/tabela_cultura · 2025/26 · cultura | Produtividade realizada (sc/ha) | Soja | OK | 57.6767 | 57.7000 | F4 |
| p3_custo_ha/tabela_cultura · 2025/26 · cultura | Custo total por saca (com rateio) | Soja | OK | 101.2280 | 101.2300 | F4 |
| p3_custo_ha/tabela_cultura · 2025/26 · cultura | Produtividade realizada (sc/ha) | Milho 2a safra | OK | 103.1383 | 103.1000 | F4 |
| p3_custo_ha/tabela_cultura · 2025/26 · cultura | Custo total por saca (com rateio) | Milho 2a safra | OK | 45.4508 | 45.4500 | F4 |
| p4_preco_quantidade/card_1 · 2024/25 · total | Orçado de insumos R$ | 2024/25 | OK | 64,106,091.9100 | 64,106,091.9100 | F4 |
| p4_preco_quantidade/card_1 · 2025/26 · total | Orçado de insumos R$ | 2025/26 | OK | 66,405,772.4900 | 66,405,772.4900 | F4 |
| p4_preco_quantidade/card_1 · 2026/27 · total | Orçado de insumos R$ | 2026/27 | OK | 29,708,292.0100 | 29,708,292.0100 | F4 |
| p4_preco_quantidade/card_2 · 2024/25 · total | Insumos comprados R$ | 2024/25 | OK | 67,126,236.8800 | 67,126,236.8800 | F4 |
| p4_preco_quantidade/card_2 · 2025/26 · total | Insumos comprados R$ | 2025/26 | OK | 65,020,330.6800 | 65,020,330.6800 | F4 |
| p4_preco_quantidade/card_2 · 2026/27 · total | Insumos comprados R$ | 2026/27 | OK | 30,709,636.6200 | 30,709,636.6200 | F4 |
| p4_preco_quantidade/card_3 · 2024/25 · total | Efeito preço insumos R$ | 2024/25 | OK | 2,379,186.6603 | 2,379,186.6600 | F4 |
| p4_preco_quantidade/card_3 · 2025/26 · total | Efeito preço insumos R$ | 2025/26 | OK | -2,491,006.0250 | -2,491,006.0300 | F4 |
| p4_preco_quantidade/card_3 · 2026/27 · total | Efeito preço insumos R$ | 2026/27 | OK | 825,512.5550 | 825,512.5600 | F4 |
| p4_preco_quantidade/card_4 · 2024/25 · total | Efeito quantidade insumos R$ | 2024/25 | OK | 640,958.3197 | 640,958.3200 | F4 |
| p4_preco_quantidade/card_4 · 2025/26 · total | Efeito quantidade insumos R$ | 2025/26 | OK | 1,105,564.1950 | 1,105,564.2000 | F4 |
| p4_preco_quantidade/card_4 · 2026/27 · total | Efeito quantidade insumos R$ | 2026/27 | OK | 175,832.0650 | 175,832.0600 | F4 |
| p4_preco_quantidade/efeitos_categoria · 2024/25 · soma | Efeito preço insumos R$ | 2024/25 | OK | 2,379,186.6603 | 2,379,186.6600 | F4 |
| p4_preco_quantidade/efeitos_categoria · 2024/25 · soma | Efeito quantidade insumos R$ | 2024/25 | OK | 640,958.3197 | 640,958.3200 | F4 |
| p4_preco_quantidade/efeitos_categoria · 2025/26 · soma | Efeito preço insumos R$ | 2025/26 | OK | -2,491,006.0250 | -2,491,006.0300 | F4 |
| p4_preco_quantidade/efeitos_categoria · 2025/26 · soma | Efeito quantidade insumos R$ | 2025/26 | OK | 1,105,564.1950 | 1,105,564.2000 | F4 |
| p4_preco_quantidade/efeitos_categoria · 2026/27 · soma | Efeito preço insumos R$ | 2026/27 | OK | 825,512.5550 | 825,512.5600 | F4 |
| p4_preco_quantidade/efeitos_categoria · 2026/27 · soma | Efeito quantidade insumos R$ | 2026/27 | OK | 175,832.0650 | 175,832.0600 | F4 |
| p4_preco_quantidade/tabela_insumo · 2024/25 · total | Insumos comprados R$ | 2024/25 | OK | 67,126,236.8800 | 67,126,236.8800 | F4 |
| p4_preco_quantidade/tabela_insumo · 2024/25 · total | Efeito preço insumos R$ | 2024/25 | OK | 2,379,186.6603 | 2,379,186.6600 | F4 |
| p4_preco_quantidade/tabela_insumo · 2024/25 · total | Efeito quantidade insumos R$ | 2024/25 | OK | 640,958.3197 | 640,958.3200 | F4 |
| p4_preco_quantidade/tabela_insumo · 2025/26 · total | Insumos comprados R$ | 2025/26 | OK | 65,020,330.6800 | 65,020,330.6800 | F4 |
| p4_preco_quantidade/tabela_insumo · 2025/26 · total | Efeito preço insumos R$ | 2025/26 | OK | -2,491,006.0250 | -2,491,006.0300 | F4 |
| p4_preco_quantidade/tabela_insumo · 2025/26 · total | Efeito quantidade insumos R$ | 2025/26 | OK | 1,105,564.1950 | 1,105,564.2000 | F4 |
| p4_preco_quantidade/tabela_insumo · 2026/27 · total | Insumos comprados R$ | 2026/27 | OK | 30,709,636.6200 | 30,709,636.6200 | F4 |
| p4_preco_quantidade/tabela_insumo · 2026/27 · total | Efeito preço insumos R$ | 2026/27 | OK | 825,512.5550 | 825,512.5600 | F4 |
| p4_preco_quantidade/tabela_insumo · 2026/27 · total | Efeito quantidade insumos R$ | 2026/27 | OK | 175,832.0650 | 175,832.0600 | F4 |
| p5_insumos_diesel/card_1 · 2024/25 · total | Preço pago vs ANP S10 MT (R$/l) | 2024/25 | OK | -0.1043 | -0.1040 | F4 |
| p5_insumos_diesel/card_1 · 2025/26 · total | Preço pago vs ANP S10 MT (R$/l) | 2025/26 | OK | -0.2799 | -0.2800 | F4 |
| p5_insumos_diesel/card_1 · 2026/27 · total | Preço pago vs ANP S10 MT (R$/l) | 2026/27 | OK | -0.2597 | -0.2600 | F4 |
| p5_insumos_diesel/card_2 · 2024/25 · total | Efeito preço diesel R$ | 2024/25 | OK | 228,018.4360 | 228,018.4400 | F4 |
| p5_insumos_diesel/card_2 · 2025/26 · total | Efeito preço diesel R$ | 2025/26 | OK | 451,140.3850 | 451,140.3900 | F4 |
| p5_insumos_diesel/card_2 · 2026/27 · total | Efeito preço diesel R$ | 2026/27 | OK | 144,336.4900 | 144,336.4900 | F4 |
| p5_insumos_diesel/card_3 · 2024/25 · total | Efeito quantidade diesel R$ | 2024/25 | OK | -7,329.5660 | -7,329.5700 | F4 |
| p5_insumos_diesel/card_3 · 2025/26 · total | Efeito quantidade diesel R$ | 2025/26 | OK | 194,684.1350 | 194,684.1400 | F4 |
| p5_insumos_diesel/card_3 · 2026/27 · total | Efeito quantidade diesel R$ | 2026/27 | OK | 47,682.5600 | 47,682.5600 | F4 |
| p5_insumos_diesel/diesel_safras · por_safra | Custo do diesel por litro | 2024/25 | OK | 6.1357 | 6.1360 | F4 |
| p5_insumos_diesel/diesel_safras · por_safra | Preço ANP diesel S10 MT | 2024/25 | OK | 6.2400 | 6.2400 | F4 |
| p5_insumos_diesel/diesel_safras · por_safra | Custo do diesel por litro | 2025/26 | OK | 6.4501 | 6.4500 | F4 |
| p5_insumos_diesel/diesel_safras · por_safra | Preço ANP diesel S10 MT | 2025/26 | OK | 6.7300 | 6.7300 | F4 |
| p5_insumos_diesel/diesel_safras · por_safra | Custo do diesel por litro | 2026/27 | OK | 7.2570 | 7.2570 | F4 |
| p5_insumos_diesel/diesel_safras · por_safra | Preço ANP diesel S10 MT | 2026/27 | OK | 7.5167 | 7.5170 | F4 |
| p5_insumos_diesel/efeito_preco_insumo · 2024/25 · soma | Efeito preço insumos R$ | 2024/25 | OK | 2,379,186.6603 | 2,379,186.6600 | F4 |
| p5_insumos_diesel/efeito_preco_insumo · 2025/26 · soma | Efeito preço insumos R$ | 2025/26 | OK | -2,491,006.0250 | -2,491,006.0300 | F4 |
| p5_insumos_diesel/efeito_preco_insumo · 2026/27 · soma | Efeito preço insumos R$ | 2026/27 | OK | 825,512.5550 | 825,512.5600 | F4 |
| p5_insumos_diesel/tabela_insumos · 2024/25 · total | Insumos comprados R$ | 2024/25 | OK | 67,126,236.8800 | 67,126,236.8800 | F4 |
| p5_insumos_diesel/tabela_insumos · 2024/25 · total | Orçado de insumos R$ | 2024/25 | OK | 64,106,091.9100 | 64,106,091.9100 | F4 |
| p5_insumos_diesel/tabela_insumos · 2024/25 · total | Insumos sem lançamento no realizado R$ | 2024/25 | OK | 71,823.4500 | 71,823.4500 | F4 |
| p5_insumos_diesel/tabela_insumos · 2025/26 · total | Insumos comprados R$ | 2025/26 | OK | 65,020,330.6800 | 65,020,330.6800 | F4 |
| p5_insumos_diesel/tabela_insumos · 2025/26 · total | Orçado de insumos R$ | 2025/26 | OK | 66,405,772.4900 | 66,405,772.4900 | F4 |
| p5_insumos_diesel/tabela_insumos · 2025/26 · total | Insumos sem lançamento no realizado R$ | 2025/26 | OK | 17,491.2300 | 17,491.2300 | F4 |
| p5_insumos_diesel/tabela_insumos · 2026/27 · total | Insumos comprados R$ | 2026/27 | OK | 30,709,636.6200 | 30,709,636.6200 | F4 |
| p5_insumos_diesel/tabela_insumos · 2026/27 · total | Orçado de insumos R$ | 2026/27 | OK | 29,708,292.0100 | 29,708,292.0100 | F4 |
| p5_insumos_diesel/tabela_insumos · 2026/27 · total | Insumos sem lançamento no realizado R$ | 2026/27 | OK | 0.0000 | 0.0000 | F4 |

Medidas mostradas sem número de referência na F4 (conferidas só pela F4 das medidas):

- p3_custo_ha · Diesel por ha
- p3_custo_ha · Insumos por ha
- p3_custo_ha · Produtividade realizada (sc/ha)
- p3_custo_ha · Produtividade realizada (sc/ha) · 2026/27 Milho 2a safra
- p3_custo_ha · Produtividade realizada (sc/ha) · 2026/27 Soja
- p3_custo_ha · Realizado com rateio por ha · 2026/27 Milho 2a safra
- p3_custo_ha · Realizado com rateio por ha · 2026/27 Soja
- p3_custo_ha · Área plantada (ha)
- p3_custo_ha · Área plantada (ha) · 2024/25 Milho 2a safra
- p3_custo_ha · Área plantada (ha) · 2024/25 Soja
- p3_custo_ha · Área plantada (ha) · 2025/26 Milho 2a safra
- p3_custo_ha · Área plantada (ha) · 2025/26 Soja
- p3_custo_ha · Área plantada (ha) · 2026/27 Milho 2a safra
- p3_custo_ha · Área plantada (ha) · 2026/27 Soja
