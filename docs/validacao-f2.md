# Validação da F2 (Power Query) contra o gabarito

**Resultado: TUDO OK.** Todas as checagens passaram, com diferença de valor **menor que R$ 0,01** (a diferença máxima encontrada foi 0,000000).
Executado em 20/12/2026 com Power BI Desktop 2.155.756.0 (26.06); ver [ambiente.md](ambiente.md).

## Como foi conferido

O gerador da F1 guardou a "resposta certa" em `docs/gabarito/` (lançamentos limpos, lista de erros injetados, conferência do orçamento).
Depois de atualizar o modelo, as tabelas finais (16 desde a F3, com `dFazenda`) são exportadas e comparadas com o gabarito pelo script `scripts/validacao/validar_f2.py`.

Para repetir (com `FazendaModelo.pbip` aberto no Power BI Desktop e `pPastaDados` apontando para `data/raw`):

```
powershell -File scripts/validacao/exportar_tabelas.ps1 -Atualizar -Saida "$env:TEMP\fazenda_tsv"
python -I scripts/validacao/validar_f2.py "$env:TEMP\fazenda_tsv"
```

O script devolve `RESULTADO: TUDO OK` (código de saída 0) ou lista cada `FALHA` (código 1).
Ele usa só consultas de leitura ao modelo; nenhuma medida DAX do modelo é usada (as medidas são da F4).

## Linhas por tabela

| Tabela | Linhas | Tabela | Linhas |
|---|---:|---|---:|
| fRealizado | 8.826 | dCalendario | 1.826 |
| fExcecoes | 9 | dConta | 40 |
| fOrcado | 2.223 | dCentroCusto | 11 |
| fOperacoes | 3.404 | dTalhao | 41 |
| fInsumos | 8.379 | dCultura | 2 |
| fProducao | 204 | dAtividade | 9 |
| fPrecoDiesel | 282 | dInsumo | 18 |
| fPremissas | 114 | | |

## Lançamentos (realizado)

| Conferência | Resultado |
|---|---|
| Lançamentos verdadeiros no gabarito | 8.835 |
| `fRealizado` + `fExcecoes` | 8.826 + 9 = **8.835** (os 9 valores nulos vão para `fExcecoes`) |
| `id_lancamento` | iguais aos do gabarito, sem repetição |
| Valor, data e conta, linha a linha | sem diferença (inclui as 71 contas inativas remapeadas pelo histórico) |
| Centro de custo | 40 recuperados; **13 ficam em `SEM CADASTRO`** (código irrecuperável, R$ 313.725,57) |
| Fornecedor | 265 padronizados, 0 diferentes da grafia original; 32 fornecedores distintos |
| Duplicidade exata (35) | 1 linha de cada mantida |
| Duplicidade por documento (27) | 0 presentes (todas removidas) |

Total realizado por safra (diferença para o gabarito: R$ 0,0000 nas três; também sem diferença nas 103 combinações safra × conta e nas combinações safra × centro de custo):

| Safra | Realizado em `fRealizado` (R$) |
|---|---:|
| 2024/25 | 110.986.134,24 |
| 2025/26 | 111.412.524,98 |
| 2026/27 (até 30/11/2026) | 39.422.622,00 |
| **Total** | **261.821.281,22** |

> Os totais por safra da F1 (111.082.218,50 / 111.452.639,08 / 39.423.879,53) **incluíam os 9 valores nulos**. Os valores verdadeiros desses 9 lançamentos somam **R$ 137.455,89** e ficam fora do realizado, em `fExcecoes`, porque o valor não existe no ERP e não foi inventado. A tabela acima compara apenas as linhas que têm valor.

### Contagem dos ajustes (coluna `ajustes`) contra o gabarito

| Erro | No gabarito | Marcado em `ajustes` |
|---|---:|---:|
| Data em texto (lançamentos) | 133 | 133 |
| Valor em formato estranho | 27 | 27 |
| Conta inativa | 71 | 71 |
| Centro de custo sem cadastro | 53 | 53 |
| Fornecedor com variação | 265 | 265 |
| Data em texto (apontamentos) | 34 | 34 |
| Talhão sem cadastro | 27 | 27 |
| Área acima da do talhão | 7 | 7 |

## Orçamento

| Conferência | Resultado |
|---|---|
| Linhas de `fOrcado` | 2.223 (= conferência do gabarito) |
| Cada conta × centro de custo × mês | 2.223 casadas, diferença máxima 0,000000 |
| Linha TOTAL e coluna "Total safra" | removidas (nenhuma linha TOTAL em `fOrcado`) |

| Safra | Orçado (R$) |
|---|---:|
| 2024/25 | 107.047.178,84 |
| 2025/26 | 111.691.302,54 |
| 2026/27 | 111.801.645,27 |

## Operações, insumos e demais tabelas

- `fOperacoes`: 3.404 linhas (= apontamentos do ERP); datas e áreas iguais à verdade (7 áreas ×10 corrigidas); talhões: 18 recuperados e **9 em `SEM CADASTRO`**; 452 horas de máquina vazias preservadas (serviço terceirizado, não é erro).
- `fInsumos`: 8.379 linhas, R$ 162.856.204,18.
- `fProducao` (204), `fPrecoDiesel` (282) e `fPremissas` (114): linhas conferem com os CSVs.
- `dConta`, `dCentroCusto`, `dTalhao`: cobrem todos os códigos usados pelos fatos (inclui `SEM CADASTRO`).
- `dCalendario`: 01/09/2022 a 31/08/2027, 1.826 dias sem repetição; 31/08/2025 cai na safra 2024/25, 01/09/2025 na 2025/26 e 31/08/2027 na 2026/27; cobre todas as datas dos fatos.

## Teste do parâmetro `pPastaDados`

- Apontado para uma **cópia** da pasta em outro lugar: a carga funcionou (8.826 linhas de realizado, 2.223 de orçado).
- Apontado para uma pasta **inexistente**: falhou com `DataSource.NotFound` mostrando o caminho esperado (prova de que o parâmetro comanda a leitura).
- Valor padrão restaurado depois dos testes.

## O que fica de fora (por decisão)

- **9 valores nulos:** ficam em `fExcecoes`; sem valor inventado.
- **13 lançamentos e 9 apontamentos** com código sem cadastro é irrecuperável: entram em `SEM CADASTRO`.
- Relacionamentos (F3) e medidas DAX (F4): não fazem parte da F2.
