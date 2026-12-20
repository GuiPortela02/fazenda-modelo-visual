# Validação da F4 (medidas DAX)

**Resultado: TUDO OK.** Executado em 20/12/2026 com Power BI Desktop 2.155.756.0, depois de fechar o Desktop, reabrir `FazendaModelo.pbip` a partir dos arquivos do repositório e mandar uma recarga completa (sem erro, inclusive a tabela calculada `_Medidas`).

| Verificação | Script | Resultado |
|---|---|---|
| Medidas x contas refeitas em Python a partir dos CSVs | `consultar_medidas.ps1` + `conferir_medidas.py` | **55 de 55 OK** |
| Modelo (relacionamentos, ambiguidade, chaves, propagação, totais) | `validar_modelo.ps1` | **73 de 73 OK** (a `_Medidas` não tem relacionamento; continuam 24) |
| Power Query x gabarito (16 tabelas exportadas) | `exportar_tabelas.ps1 -Atualizar` + `validar_f2.py` | **TUDO OK** |

## Como a conferência funciona

1. `consultar_medidas.ps1` roda 47 consultas `EVALUATE` com as medidas no modelo aberto (só leitura) e grava `teste / chave / valor` num `.tsv`.
2. `conferir_medidas.py` refaz cada número **sem Power BI**, em pandas, a partir de `docs/gabarito/realizado_limpo.csv` (sem os 9 valores nulos), `docs/gabarito/orcamento_conferencia.csv` e dos CSVs brutos (insumos, premissas, produção, ANP, apontamentos, cadastros). Depois compara chave a chave.
3. Critério: diferença **menor que R$ 0,01**. Exceção: a identidade preço + quantidade dos insumos usa **R$ 0,05**, porque o orçado gravado foi arredondado ao centavo linha a linha e a premissa (dose × preço × área) não. A maior diferença encontrada foi R$ 0,02.
4. Além das contas independentes, o script confere os totais fechados na F3, até o centavo: realizado R$ 261.821.281,22 (110.986.134,24 / 111.412.524,98 / 39.422.622,00) e orçado 107.047.178,84 / 111.691.302,54 / 111.801.645,27.

Para repetir (com `FazendaModelo.pbip` aberto no Desktop e dados carregados):

```
powershell -File scripts/validacao/consultar_medidas.ps1 -Saida "$env:TEMP\medidas_f4.tsv"
python scripts/validacao/conferir_medidas.py "$env:TEMP\medidas_f4.tsv" --md "$env:TEMP\conferencia_f4.md"
```

## Dois achados durante a validação (corrigidos)

- **Arredondamento monetário no DAX.** O efeito preço dos insumos era `(valor ÷ quantidade − preço orçado) × quantidade`. No DAX, R$ ÷ número continua monetário e é arredondado para 4 casas. Com milhões de kg, a identidade preço + quantidade errava até R$ 333 por safra. A medida passou a ser `valor − preço orçado × quantidade`, sem dividir.
- **Filtro de conta nos insumos.** `dInsumo` não tem relacionamento com `dConta`. Por isso `Insumos comprados R$` ignorava um filtro de conta. Agora a medida aplica o filtro de `dConta` pela conta do cadastro de insumos (`TREATAS`). A identidade passou a fechar também por safra × cultura × conta.

## Números de referência (dados fictícios; só o preço ANP é real)

| Safra | Realizado (meses fechados) | Orçado (meses fechados) | Desvio R$ | Desvio % |
|---|---|---|---|---|
| 2024/25 | 110.986.134,24 | 107.047.178,84 | +3.938.955,40 | +3,7% |
| 2025/26 | 111.412.524,98 | 111.691.302,54 | −278.777,56 | −0,2% |
| 2026/27 (set-nov) | 39.422.622,00 | 38.029.962,76 | +1.392.659,24 | +3,7% |

| Safra | Insumos comprados | Orçado de insumos | Efeito preço | Efeito quantidade | Sem lançamento no ERP |
|---|---|---|---|---|---|
| 2024/25 | 67.126.236,88 | 64.106.091,91 | +2.379.186,66 | +640.958,32 | 71.823,45 |
| 2025/26 | 65.020.330,68 | 66.405.772,49 | −2.491.006,03 | +1.105.564,20 | 17.491,23 |
| 2026/27 (set-nov) | 30.709.636,62 | 29.708.292,01 | +825.512,56 | +175.832,06 | 0,00 |

| Safra | Litros | R$/l pago | ANP S10 MT | Pago − ANP | Efeito preço diesel | Efeito litros diesel |
|---|---|---|---|---|---|---|
| 2024/25 | 771.122 | 6,136 | 6,240 | −0,104 | +228.018,44 | −7.329,57 |
| 2025/26 | 805.431 | 6,450 | 6,730 | −0,280 | +451.140,39 | +194.684,14 |
| 2026/27 (set-nov) | 259.117 | 7,257 | 7,517 | −0,260 | +144.336,49 | +47.682,56 |

| Safra | Cultura | Direto R$/ha | Com rateio R$/ha | Orçado com rateio R$/ha | Produtividade (sc/ha) | Custo total R$/sc |
|---|---|---|---|---|---|---|
| 2024/25 | Soja | 4.972,59 | 5.844,75 | 5.634,49 | 64,2 | 90,98 |
| 2025/26 | Soja | 4.894,21 | 5.838,49 | 5.875,77 | 57,7 | 101,23 |
| 2024/25 | Milho 2ª safra | 3.770,51 | 4.641,32 | 4.492,38 | 111,8 | 41,51 |
| 2025/26 | Milho 2ª safra | 3.745,15 | 4.687,72 | 4.691,62 | 103,1 | 45,45 |

## Resultados da conferência

| Teste | Resultado | Detalhe |
|---|---|---|
| realizado_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| orcado_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| realizado_total | OK | 1 valores, maior diferença 0.0000 (tolerância 0.01) |
| orcado_total | OK | 1 valores, maior diferença 0.0000 (tolerância 0.01) |
| realizado_fechado_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| orcado_fechado_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| desvio_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| desvio_pct_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| desvio_safra_conta | OK | 103 valores, maior diferença 0.0000 (tolerância 0.01) |
| desvio_safra_cc | OK | 31 valores, maior diferença 0.0000 (tolerância 0.01) |
| realizado_acum_mes | OK | 27 valores, maior diferença 0.0000 (tolerância 0.01) |
| realizado_acum_ant_mes | OK | 15 valores, maior diferença 0.0000 (tolerância 0.01) |
| orcado_acum_mes | OK | 36 valores, maior diferença 0.0000 (tolerância 0.01) |
| orcado_acum_fech_mes | OK | 27 valores, maior diferença 0.0000 (tolerância 0.01) |
| safra_anterior_safra | OK | 2 valores, maior diferença 0.0000 (tolerância 0.01) |
| variacao_ant_safra | OK | 2 valores, maior diferença 0.0000 (tolerância 0.01) |
| orcado_um_dia | OK | esperado em branco; medida = em branco |
| desvio_um_dia | OK | esperado em branco; medida = em branco |
| orcado_mes_inteiro | OK | 1 valores, maior diferença 0.0000 (tolerância 0.01) |
| producao_um_mes | OK | esperado em branco; medida = em branco |
| rateio_real_safra_faz_cult | OK | 18 valores, maior diferença 0.0000 (tolerância 0.01) |
| realizado_com_rateio_tot | OK | 1 valores, maior diferença 0.0000 (tolerância 0.01) |
| orcado_com_rateio_tot | OK | 1 valores, maior diferença 0.0000 (tolerância 0.01) |
| realizado_com_rateio_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| area_plantada_safra_cult | OK | 6 valores, maior diferença 0.0000 (tolerância 0.01) |
| direto_ha_safra_cult | OK | 6 valores, maior diferença 0.0000 (tolerância 0.01) |
| com_rateio_ha_safra_cult | OK | 6 valores, maior diferença 0.0000 (tolerância 0.01) |
| orc_com_rateio_ha_safra_cult | OK | 6 valores, maior diferença 0.0000 (tolerância 0.01) |
| producao_safra_cult | OK | 4 valores, maior diferença 0.0000 (tolerância 0.01) |
| produtiv_real_safra_cult | OK | 4 valores, maior diferença 0.0000 (tolerância 0.01) |
| produtiv_orc_safra_cult | OK | 6 valores, maior diferença 0.0000 (tolerância 0.01) |
| custo_total_sc_safra_cult | OK | 4 valores, maior diferença 0.0000 (tolerância 0.01) |
| insumos_comprados_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| insumos_comprados_safra_conta | OK | 31 valores, maior diferença 0.0000 (tolerância 0.01) |
| orcado_insumos_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| efeito_preco_ins_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| efeito_qtd_ins_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| identidade_ins_safra_faz | OK | 9 valores, maior diferença 0.0200 (tolerância 0.05) |
| identidade_ins_safra_cult_conta | OK | 45 valores, maior diferença 0.0200 (tolerância 0.05) |
| conciliacao_insumos_erp_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| insumos_sem_lancamento | OK | 1 valores, maior diferença 0.0000 (tolerância 0.01) |
| anp_s10_mt_safra | OK | 5 valores, maior diferença 0.0000 (tolerância 0.01) |
| litros_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| diesel_real_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| efeito_preco_diesel_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| efeito_qtd_diesel_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| identidade_diesel_safra | OK | 3 valores, maior diferença 0.0000 (tolerância 0.01) |
| F3 realizado 2024/25 | OK | medida 110,986,134.24 x F3 110,986,134.24 |
| F3 realizado 2025/26 | OK | medida 111,412,524.98 x F3 111,412,524.98 |
| F3 realizado 2026/27 | OK | medida 39,422,622.00 x F3 39,422,622.00 |
| F3 orçado 2024/25 | OK | medida 107,047,178.84 x F3 107,047,178.84 |
| F3 orçado 2025/26 | OK | medida 111,691,302.54 x F3 111,691,302.54 |
| F3 orçado 2026/27 | OK | medida 111,801,645.27 x F3 111,801,645.27 |
| F3 realizado total | OK | medida 261,821,281.22 x F3 261,821,281.22 |
| Realizado acumulado em branco depois de nov/2026 | OK | 0 meses com valor |
