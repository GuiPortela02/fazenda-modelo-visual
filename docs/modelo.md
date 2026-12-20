# Modelo semântico (F3): como as tabelas se ligam

O modelo é uma **estrela**: tabelas de fatos (o que aconteceu, em números) no meio e dimensões (os "por quê", como data, conta, fazenda) ao redor.
Foram criados **24 relacionamentos**, todos **ativos, de muitos para um e com filtro em uma direção só** (da dimensão para o fato). Nenhum é bidirecional.

> Esta fase só monta o modelo. As **medidas DAX** (custo por hectare, desvio contra orçamento etc.) são da F4: o modelo ainda não tem nenhuma.

## Diagrama

```mermaid
erDiagram
    dCalendario ||--o{ fRealizado : "data"
    dCalendario ||--o{ fOrcado : "data (dia 01)"
    dCalendario ||--o{ fOperacoes : "data"
    dCalendario ||--o{ fInsumos : "data"
    dCalendario ||--o{ fProducao : "data_safra (01/09)"
    dCalendario ||--o{ fPremissas : "data_safra (01/09)"
    dCalendario ||--o{ fPrecoDiesel : "mes (dia 01)"

    dConta ||--o{ fRealizado : "cod_conta"
    dConta ||--o{ fOrcado : "cod_conta"

    dCentroCusto ||--o{ fRealizado : "cod_cc"
    dCentroCusto ||--o{ fOrcado : "cod_cc"
    dFazenda ||--o{ dCentroCusto : "cod_fazenda"
    dCultura ||--o{ dCentroCusto : "cod_cultura"

    dTalhao ||--o{ fOperacoes : "cod_talhao"
    dTalhao ||--o{ fInsumos : "cod_talhao"
    dTalhao ||--o{ fProducao : "cod_talhao"
    dFazenda ||--o{ dTalhao : "cod_fazenda"

    dCultura ||--o{ fOperacoes : "cod_cultura"
    dCultura ||--o{ fInsumos : "cod_cultura"
    dCultura ||--o{ fProducao : "cod_cultura"
    dCultura ||--o{ fPremissas : "cod_cultura"

    dAtividade ||--o{ fOperacoes : "cod_atividade"
    dAtividade ||--o{ fInsumos : "cod_atividade"
    dInsumo ||--o{ fInsumos : "cod_insumo"
```

`fExcecoes` fica de fora de propósito (veja abaixo). O filtro anda sempre no sentido `dimensão → fato`; `dFazenda` e `dCultura` filtram também os centros de custo e os talhões, e estes filtram os fatos.

## Relacionamentos

| # | De (lado "muitos") | Para (lado "um") | Observação |
|---|---|---|---|
| 1 | `fRealizado[data]` | `dCalendario[Data]` | grão diário |
| 2 | `fRealizado[cod_conta]` | `dConta[cod_conta]` | |
| 3 | `fRealizado[cod_cc]` | `dCentroCusto[cod_cc]` | 13 lançamentos caem em `SEM CADASTRO` |
| 4 | `fOrcado[data]` | `dCalendario[Data]` | grão **mensal**: a data é sempre o dia 01 |
| 5 | `fOrcado[cod_conta]` | `dConta[cod_conta]` | grão do orçado: mês × conta × centro de custo |
| 6 | `fOrcado[cod_cc]` | `dCentroCusto[cod_cc]` | |
| 7 | `fOperacoes[data]` | `dCalendario[Data]` | |
| 8 | `fOperacoes[cod_talhao]` | `dTalhao[cod_talhao]` | 9 apontamentos caem em `SEM CADASTRO` |
| 9 | `fOperacoes[cod_cultura]` | `dCultura[cod_cultura]` | |
| 10 | `fOperacoes[cod_atividade]` | `dAtividade[cod_atividade]` | |
| 11 | `fInsumos[data]` | `dCalendario[Data]` | |
| 12 | `fInsumos[cod_talhao]` | `dTalhao[cod_talhao]` | |
| 13 | `fInsumos[cod_cultura]` | `dCultura[cod_cultura]` | |
| 14 | `fInsumos[cod_atividade]` | `dAtividade[cod_atividade]` | |
| 15 | `fInsumos[cod_insumo]` | `dInsumo[cod_insumo]` | |
| 16 | `fProducao[data_safra]` | `dCalendario[Data]` | grão de **safra**: 01/09 do ano de início |
| 17 | `fProducao[cod_talhao]` | `dTalhao[cod_talhao]` | |
| 18 | `fProducao[cod_cultura]` | `dCultura[cod_cultura]` | |
| 19 | `fPremissas[data_safra]` | `dCalendario[Data]` | grão de safra |
| 20 | `fPremissas[cod_cultura]` | `dCultura[cod_cultura]` | |
| 21 | `fPrecoDiesel[mes]` | `dCalendario[Data]` | grão mensal (dia 01) |
| 22 | `dTalhao[cod_fazenda]` | `dFazenda[cod_fazenda]` | dimensão ligada a dimensão (um nível de "floco de neve") |
| 23 | `dCentroCusto[cod_fazenda]` | `dFazenda[cod_fazenda]` | `CORP` = custo corporativo |
| 24 | `dCentroCusto[cod_cultura]` | `dCultura[cod_cultura]` | `NA` = custo sem cultura (frota, administração) |

## Decisões de desenho (e por quê)

**Filtro em uma direção só.** Nenhum caso exigiu filtro bidirecional. Ele deixaria o resultado depender do caminho e abriria brecha para caminhos duplos. Se a F4 precisar de algo que pareça pedir isso, a saída é uma medida (`CALCULATE`/`TREATAS`), não mudar o relacionamento.

**Sem caminhos duplos.** Entre quaisquer duas tabelas há no máximo **um** caminho de filtro (conferido por script, ver validação). Por isso `fInsumos[cod_fazenda]` **não** foi ligada a `dFazenda`: já existe o caminho `dFazenda → dTalhao → fInsumos`, e um segundo criaria ambiguidade. A coluna fica escondida.

**Fazenda e cultura são dimensões compartilhadas.** `dFazenda` (nova) e `dCultura` filtram os custos (via centro de custo) e o campo (via talhão) com o mesmo item de filtro. Assim um único "Fazenda = Boa Vista" vale para realizado, orçado, operações, insumos e produção. Os nomes por extenso saíram de `dCentroCusto` e `dTalhao` (que agora guardam só o código), sem duplicar texto.

**O orçado tem outro grão.** O orçamento é mês × conta × centro de custo, não diário. Ele liga ao calendário pelo **dia 01 de cada mês**. Consequências para quem monta visual:
- use `AnoSafra`, `NomeMes`, `MesAno` ou `TrimestreSafra`; **não** use `Data` (dia) em eixo ou filtro quando houver orçado, porque ele só existe no dia 01;
- o orçado vai até 08/2027; o realizado, até 30/11/2026 (`MesFechado`).

**Produção e premissas têm grão de safra.** Não existe dimensão de safra separada: `data_safra` (01/09) liga ao calendário, então só aparecem em filtros de **ano-safra**. Filtros de mês ou trimestre escondem a produção. A F4 deve tratar isso nas medidas (por exemplo, custo por saca sempre no nível da safra).

**`SEM CADASTRO` em vez de sumir.** Códigos que não existem no cadastro (13 lançamentos, R$ 313.725,57, 0,12% do realizado; 9 apontamentos, 3.915,4 litros de diesel) caem no membro `SEM CADASTRO` de `dCentroCusto` e `dTalhao` (e, por herança, `dFazenda` e `dCultura`). O valor aparece nos totais e no relatório; nada some. O mesmo texto serve de chave e de rótulo.

**Sem relacionamento, de propósito**

| Tabela/coluna | Motivo |
|---|---|
| `fExcecoes` | Registros fora do realizado (valor nulo). Serve para auditar; ligar ao calendário ou às dimensões faria os valores aparecerem onde não devem. |
| `fPremissas[cod_item]` → `dInsumo` | 6 dos códigos de item (diesel, produtividade, serviços...) não são insumos cadastrados; a ligação deixaria linhas sem par. |
| `dInsumo[cod_conta]` → `dConta` | O caminho oficial para a conta é o lançamento (`fRealizado`); um segundo caminho criaria ambiguidade. |
| `fInsumos[id_lancamento]` ↔ `fRealizado` | É ligação entre dois fatos (muitos para muitos). Fica como coluna escondida para a F4 decidir. |
| `fPrecoDiesel[uf]` | Sem dimensão de UF: a série traz GO, MS e MT e dois produtos. A F4 filtra MT e Diesel S10 na medida. |

## Organização do modelo

**Grupos de consultas** (pastas no editor do Power Query): `Parâmetros` (`pPastaDados`, `pDataCorte`), `Staging` (as funções `fn*` e as consultas `stg_*`), `Fatos` (7 tabelas), `Dimensões` (8 tabelas) e `Exceções` (`fExcecoes`).

**Calendário** (`dCalendario`): de 01/09/2022 a 31/08/2027 (1.826 dias), marcado como tabela de datas. Colunas visíveis: `Data`, `AnoSafra` (ex.: `2026/27`), `TrimestreSafra`, `NomeMes` (ordenado set = 1 ... ago = 12), `MesAbrev`, `MesAno`, `MesSafra`, `AnoCivil` e `MesFechado` (verdadeiro quando o mês termina até `pDataCorte`, 30/11/2026). Hierarquia **Safra** (ano-safra > trimestre > mês).

**Escondido nas fatos:** chaves de relacionamento (`data`, `cod_*`, `data_safra`), identificadores técnicos (`id_apontamento`, `id_movimento`) e `safra` (o filtro de safra deve vir do calendário). Ficam visíveis o que é número de negócio e o detalhe do lançamento.

**Pastas de exibição:** `Detalhe do lançamento` (fornecedor, documento, origem, histórico) e `Auditoria` (coluna `ajustes`, que registra as correções feitas na limpeza).

**Formatos:** valores em `R$`, áreas em `ha`, produção em `sc`, produtividade em `sc/ha`, diesel em `l`, horas em `h`, datas `dd/mm/aaaa`. Colunas numéricas **não** somam sozinhas, exceto valores, áreas, horas, litros, quantidade e produção (preços e produtividades não se somam: viram medida na F4).

**Hierarquia no plano de contas:** grupo > subgrupo > conta (ordenados pelos códigos).

Todas as tabelas e as colunas principais têm **descrição em português** (aparece ao passar o mouse sobre o campo).

## Validação

Executada em 20/12/2026 com o Power BI Desktop 2.155.756.0: o modelo abre, atualiza (recarga completa) sem erro e salva pelo próprio Desktop. O script `scripts/validacao/validar_modelo.ps1` roda **73 testes, todos OK**; o resultado está em [validação-f3.md](validacao-f3.md). O `validar_f2.py` continua em "TUDO OK" (a F2 não regrediu).

Resumo:

- 24 relacionamentos, 24 ativos, 0 bidirecionais, 0 pares com mais de um caminho de filtro.
- Integridade: nenhuma chave de fato sem par na dimensão (o `SEM CADASTRO` conta como par) e nenhuma chave repetida no lado "um".
- Filtros funcionam: a soma por safra, mês, conta, centro de custo, fazenda, cultura, talhão, atividade e insumo é igual ao total, sem grupo em branco (R$ 261.821.281,22 de realizado).

Para repetir (com `FazendaModelo.pbip` aberto no Desktop, já atualizado):

```
powershell -File scripts/validacao/validar_modelo.ps1 -SaidaMd "$env:TEMP\validacao_modelo.md"
```

## Pendências para a F4

- Medidas DAX (nenhuma existe ainda); a tabela `_Medidas` será criada lá.
- Tratar o grão da produção/premissas (safra) e do orçado (mês) dentro das medidas.
- Decidir a ligação `fInsumos` ↔ `fRealizado` (por `id_lancamento`) se for útil.
- Filtrar `fPrecoDiesel` por UF e produto.
