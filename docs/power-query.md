# Power Query: o que cada consulta faz

Este documento explica, em linguagem simples, como o Power BI transforma os arquivos de `data/raw/` nas tabelas do modelo.
Power Query é a parte do Power BI que **lê, limpa e organiza** os dados antes de eles entrarem no modelo.
Tudo aqui trabalha com dados **fictícios** (exceto o diesel da ANP). O código fica em
`FazendaModelo.SemanticModel/definition/expressions.tmdl` (consultas auxiliares) e em `tables/*.tmdl` (consultas finais).

## A ideia em um desenho

```
data/raw/*.csv, orcamento.xlsx
        |  (leitura: tudo como texto)
        v
  stg_*  (staging: cópia fiel do arquivo, não carrega no modelo)
        |  (limpeza em passos nomeados)
        v
  stg_LancamentosTratados / stg_ApontamentosTratados
        |
        v
  Tabelas finais: fRealizado, fExcecoes, fOrcado, fOperacoes, fInsumos, ...
                  dCalendario, dConta, dCentroCusto, dTalhao, ...
```

- **`stg_` (staging)**: "sala de espera". Lê o arquivo exatamente como veio, tudo como texto, e **não é carregada no modelo** (carga desativada). Serve de ponto de partida para as consultas finais.
- **Tabelas finais**: as que aparecem no modelo. Fatos começam com `f` (o que aconteceu: custos, áreas, insumos) e dimensões com `d` (as "réguas": datas, contas, talhões).
- **Cada passo de limpeza tem nome e comentário em português** dentro da consulta. Para ver, abra Transformar dados e clique em cada passo em "Etapas aplicadas".

## Parâmetro e funções auxiliares

| Nome | O que faz |
|---|---|
| `pPastaDados` | **A pasta onde estão os dados** (`data/raw`). É o único lugar com caminho de pasta; para mudar de computador, troque só este valor (ver README). |
| `pDataCorte` | **Data de corte do realizado** (30/11/2026). O calendário usa para marcar `MesFechado`. Quando entrar mais um mês de realizado, é só trocar esta data. |
| `fnCaminhoArquivo` | Junta a pasta com o nome do arquivo (cuida da barra no fim). |
| `fnLerCsv` | Lê um CSV do ERP: separador `;`, acentos corretos (UTF-8), tudo como texto, primeira linha como cabeçalho. |
| `fnTextoParaData` | Converte texto em data. Entende `dd/MM/aaaa`, `dd/MM/aa`, `dd.MM.aaaa` e `aaaa-MM-dd`. Se não entender, devolve vazio (não chuta). |
| `fnTextoParaNumero` | Converte `R$ 20.196,70` e `9843.76` em número. Vazio continua vazio. |
| `fnNormalizarCodigo` | Arruma caixa alta/baixa e espaços de um código (`fz02-t09 ` vira `FZ02-T09`); se o código não existe no cadastro, vira `SEM CADASTRO`. |
| `fnLimparEspacos`, `fnChaveFornecedor` | Tiram espaços repetidos; geram uma "chave" do nome do fornecedor sem pontos, espaços e caixa, para reconhecer o mesmo fornecedor escrito de jeitos diferentes. |
| `fnDespivotarAbaOrcamento` | Transforma uma aba do orçamento (meses em colunas) em linhas (ver `fOrcado`). |

## Consultas de staging (`stg_`, carga desativada)

| Consulta | Fonte | Observação |
|---|---|---|
| `stg_Lancamentos`, `stg_Apontamentos`, `stg_InsumosMov`, `stg_Producao` | CSVs de movimento | Cópia fiel, tudo em texto. |
| `stg_PlanoContas`, `stg_CentrosCusto`, `stg_Talhoes`, `stg_Fazendas`, `stg_Culturas`, `stg_Atividades`, `stg_Insumos` | CSVs de cadastro | Cópia fiel. |
| `stg_PrecoDiesel`, `stg_OrcamentoPremissas` | CSVs | Cópia fiel. |
| `stg_Orcamento` | `orcamento.xlsx` (3 abas, uma por safra) | Lê todas as abas e aplica `fnDespivotarAbaOrcamento`. |
| `stg_FornecedoresPadrao` | derivada de `stg_Lancamentos` | Para cada fornecedor, escolhe **a grafia mais frequente** como nome padrão (empate: ordem alfabética). |
| `stg_LancamentosTratados` | `stg_Lancamentos` | **A limpeza dos lançamentos** (tabela abaixo). Dela saem `fRealizado` e `fExcecoes`. |
| `stg_ApontamentosTratados` | `stg_Apontamentos` | **A limpeza dos apontamentos** (tabela abaixo). Dela sai `fOperacoes`. |

## Cada erro injetado é o passo que trata

Os erros foram colocados de propósito pelo gerador (lista em [erros-injetados.md](erros-injetados.md)).
A coluna `ajustes` de `fRealizado` e `fOperacoes` registra, linha a linha, o que foi corrigido.

### Lançamentos do ERP (`stg_LancamentosTratados`)

| Erro (qtd. no gabarito) | Passo na consulta | Como trata |
|---|---|---|
| Duplicidade exata (35) | `SemDuplicidadeExata` | Mesma linha exportada duas vezes (mesmo `id_lancamento`): fica uma. |
| Data em texto (133) | `DataConvertida` | Converte os 4 formatos de data. |
| Valor em formato estranho (27) | `ValorConvertido` | `R$ 20.196,70` e ponto decimal viram número. |
| Valor nulo (9) | `ComMotivo` | **Não inventa valor.** A linha vai para `fExcecoes` com o motivo e sai do realizado. |
| Centro de custo sem cadastro (53) | `CentroNormalizado` | Corrige a grafia quando dá (40 casos); se o código não existe, vira `SEM CADASTRO` (13 casos). |
| Conta inativa (71) | `ContaCorrigida` | As contas legadas (`x.99.001`) são trocadas pela conta certa **a partir do histórico**: monta-se um mapa "histórico → conta" só com lançamentos de contas ativas, e só vale quando o histórico aponta para **uma única** conta. |
| Fornecedor escrito de várias formas (265) | `FornecedorOk` | Troca qualquer grafia pelo nome padrão de `stg_FornecedoresPadrao`. |
| Duplicidade por documento (27) | `SemDuplicidadeDocumento` | Mesmo documento, data, conta, centro de custo e valor com `id` novo (re-lançamento): fica o mais antigo. |

### Apontamentos operacionais (`stg_ApontamentosTratados`)

| Erro (qtd.) | Passo | Como trata |
|---|---|---|
| Data em texto (34) | `DataConvertida` | Converte `dd/MM/aa` e outros formatos. |
| Talhão sem cadastro (27) | `TalhaoNormalizado` | Corrige caixa e espaço (18 casos); o que não existe (`FZ01-T99` etc.) vira `SEM CADASTRO` (9 casos). |
| Área acima da área do talhão (7) | `AreaCorrigida` | Vírgula deslocada (valor ×10): se a área ÷ 10 cabe no talhão, corrige. |

Horas de máquina vazias (serviço terceirizado) **não são erro**: ficam vazias.

## Tabelas finais

### Fatos

| Tabela | O que é | Linhas |
|---|---|---|
| `fRealizado` | Custo realizado: um lançamento por linha, já limpo. | 8.826 |
| `fExcecoes` | Lançamentos que **não podem** entrar no realizado (hoje: os 9 de valor nulo), com o motivo. | 9 |
| `fOrcado` | Orçamento por mês × conta × centro de custo. Meses em colunas viram linhas (*unpivot*); a linha **TOTAL** e a coluna **Total safra** são removidas (senão o total seria contado duas vezes); célula vazia = sem orçamento, não vira linha. | 2.223 |
| `fOperacoes` | Apontamentos: área, horas de máquina e litros de diesel por dia × talhão × atividade. | 3.404 |
| `fInsumos` | Movimentação de insumos (quantidade, preço, valor). | 8.379 |
| `fProducao` | Área, produtividade orçada e realizada e produção por safra × talhão. Ganha `data_safra` (01/09 do ano de início da safra) para ligar ao calendário (F3). | 204 |
| `fPrecoDiesel` | Preço do diesel por mês e UF (ANP, dado público). | 282 |
| `fPremissas` | Premissas do orçamento (quantidade e preço por hectare). Ganha `data_safra`, como `fProducao`. | 114 |

### Dimensões

| Tabela | O que é | Linhas |
|---|---|---|
| `dCalendario` | Um dia por linha, de **01/09/2022** a 31/08/2027 (a safra 2022/23 inteira, para cobrir o diesel da ANP desde jan/2023). **Ano-safra vai de setembro a agosto**: 31/08/2025 é safra 2024/25 e 01/09/2025 é 2025/26. Traz `AnoCivil`, `NomeMes`, `MesSafra` (setembro = 1), `TrimestreSafra` e `MesFechado` (mês inteiro até a data de corte). | 1.826 |
| `dFazenda` | **Nova na F3.** As 3 fazendas + `CORP` (custos corporativos) + `SEM CADASTRO`. Filtra centros de custo e talhões ao mesmo tempo. | 5 |
| `dConta` | As 40 contas analíticas, com grupo, subgrupo e situação (ativa/inativa). | 40 |
| `dCentroCusto` | 10 centros de custo + `SEM CADASTRO`. Fazenda e cultura agora são **códigos** (`CORP` = sem fazenda, `NA` = sem cultura) que ligam a `dFazenda` e `dCultura`; os nomes por extenso vêm de lá. | 11 |
| `dTalhao` | 40 talhões com características + `SEM CADASTRO` (área vazia: não se inventa área). A fazenda vem de `dFazenda`. | 41 |
| `dCultura` | Soja, milho 2ª safra + `NA` (não se aplica) + `SEM CADASTRO`. | 4 |
| `dAtividade`, `dInsumo` | Cadastros simples. | 9, 18 |

`SEM CADASTRO` existe nas dimensões de propósito (o mesmo texto serve de chave e de rótulo): assim os lançamentos com código sem cadastro **aparecem** nos relatórios como "sem cadastro", em vez de sumirem ou quebrarem o relacionamento.

## Limitações conhecidas

- **Valor nulo:** os 9 lançamentos sem valor ficam em `fExcecoes`. Não há como saber o valor no ERP; o custo deles está fora do realizado (a validação mostra o valor verdadeiro só para conferência).
- **13 lançamentos em `SEM CADASTRO`:** o código do centro de custo veio ilegível (ex.: `FZ00-GER`); não dá para saber o centro certo. O valor (R$ 313.725,57) entra no total, mas sem centro de custo.
- **9 apontamentos em `SEM CADASTRO`:** talhão inexistente (`FZxxT99`).
- Os relacionamentos e a organização do modelo (grupos de consultas, pastas, formatos) estão em [modelo.md](modelo.md); as medidas DAX ficam para a F4.
