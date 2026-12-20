# Medidas DAX (F4)

Todas as medidas ficam na tabela **`_Medidas`**. É uma tabela calculada sem dados: só guarda as medidas, separadas em pastas de exibição. Cada medida tem uma descrição em português, que aparece no Power BI quando o mouse passa sobre o nome. O código está em `FazendaModelo.SemanticModel/definition/tables/_Medidas.tmdl` e no [catálogo](#catálogo) abaixo.

O DAX usa **vírgula** como separador de argumentos, `VAR` para nomear os passos e `DIVIDE` em toda divisão. Com `DIVIDE`, quando não há base a medida fica em branco, em vez de dar erro.

| Pasta | Para que serve | Medidas |
|---|---|---|
| Realizado | Custo do ERP, meses fechados, acumulado da safra, comparação com a safra anterior | 7 |
| Orçado | Orçamento mensal, meses fechados, acumulado | 4 |
| Desvio | Realizado − orçado, em R$ e % | 4 |
| Desvio > Preço x quantidade | Quanto do desvio dos insumos veio de preço e quanto veio de dose/área | 5 |
| Por hectare (+ Rateio) | Área, custo direto, rateio de frota e administração, R$/ha | 9 + 4 |
| Produção | Sacas, produtividade, custo por saca | 7 |
| Diesel | Litros, R$/l pago, ANP S10 MT, efeito preço e quantidade | 10 |
| Auxiliares (ocultas) | Testes de grão usados pelas outras medidas | 2 |

## 1. Grão: o que cada número aceita

O modelo junta fatos com grãos diferentes. As medidas protegem o usuário de somar coisas que não combinam.

| Fato | Grão | Como as medidas tratam |
|---|---|---|
| `fRealizado`, `fInsumos`, `fOperacoes` | dia | Livre: dia, mês, safra |
| `fOrcado` | **mês** (ligado ao dia 01) | `Orçado` só aparece quando o filtro cobre **meses inteiros**. Com um dia ou parte de um mês, fica em branco (medida auxiliar `_Contexto em meses inteiros`) |
| `fProducao`, `fPremissas` | **safra** (ligado a 01/09) | Produção e produtividade só aparecem com **safras inteiras** no filtro (`_Contexto em safras inteiras`). `Área plantada (ha)` é sempre lida no nível da safra, mesmo com filtro de mês, para o R$/ha de um mês usar a área da safra |

**Meses fechados.** O realizado de dez/2026 em diante ainda não existe (corte em `pDataCorte` = 30/11/2026, coluna `dCalendario[MesFechado]`). Toda comparação com o orçado (`Desvio`, efeitos preço x quantidade) usa só os meses fechados dos dois lados. Assim o orçado de meses futuros não vira "economia".

**Acumulado da safra (set-ago).** `Realizado acumulado safra` soma de 1º de setembro até o último dia do filtro, limitado ao último mês fechado. Em meses ainda não fechados fica em branco. Sem filtro de data (total geral), mostra a safra atual até nov/2026. `Orçado acumulado safra` mostra a curva completa, inclusive meses futuros. Para comparar com o realizado, use `Orçado acumulado safra (meses fechados)`.

**Safra anterior.** Duas leituras:
- `Realizado acumulado safra anterior`: o mesmo acumulado, um ano antes. Em nov/2026 soma set-nov/2025.
- `Realizado safra anterior (mesmo período)`: os mesmos dias fechados do filtro, um ano antes. Com a safra 2026/27 no filtro, compara set-nov/2026 com set-nov/2025 (R$ 39,42 mi contra R$ 37,21 mi, +5,9%), e não com a safra 2025/26 inteira.

## 2. Por hectare e rateio

- **Área.** `Área plantada (ha)` vem de `fProducao`: um talhão com soja e milho 2ª safra conta duas vezes (12.000 ha de soja + 8.777,8 ha de milho por safra). É a base certa para R$/ha de cada cultura. `Área física (ha)` (de `dTalhao`, 12.000 ha) fica disponível para quem quiser o custo por hectare de terra. Nenhuma área é inventada: o talhão `SEM CADASTRO` não tem área.
- **Custo direto.** `Realizado direto` e `Orçado direto` usam só os centros de custo **produtivos** (soja e milho de cada fazenda).
- **Rateio em medidas separadas** (pasta *Por hectare > Rateio*), seguindo o critério do cadastro de centros de custo (`criterio_rateio`):
  - frota e oficina de cada fazenda vão para as culturas **da mesma fazenda**, pela área plantada de cada cultura na safra;
  - a administração central (`ADM-CEN`) é dividida entre as fazendas pela **área física**, e dentro de cada fazenda pela área plantada de cada cultura.
- `Realizado com rateio` = direto + `SEM CADASTRO` + parte rateada. No total é **igual** ao `Realizado` (R$ 261.821.281,22): o rateio só redistribui, não cria nem some custo. O mesmo vale para o orçado (R$ 330.540.126,65).
- **Atenção na safra em andamento.** `fProducao` já traz a área **planejada** do milho 2026/27. Por isso o milho recebe parte da frota e da administração já em set-nov/2026, antes do plantio. O R$/ha de 2026/27 não é comparável com uma safra fechada.
- O ERP não lança custo por talhão. Por isso as medidas de R$/ha ficam em branco com filtro de talhão ou de centro de custo. `Insumos por ha` e `Diesel por ha` funcionam por talhão, porque a movimentação de insumos e os apontamentos têm talhão.

## 3. Insumos: preço x quantidade e a ligação `fInsumos` ↔ `fRealizado`

**Decisão: não existe relacionamento físico entre `fInsumos` e `fRealizado`.** As duas são fatos. Um relacionamento entre elas pelo `id_lancamento` seria de muitos para muitos (um lançamento do ERP pode ter vários movimentos de insumo) e criaria um segundo caminho de filtro entre as dimensões, que é o tipo de ambiguidade que a F3 eliminou. Quando é preciso cruzar as duas, a medida faz a ponte com `TREATAS` pelo `id_lancamento`, só naquele cálculo:

- `Insumos sem lançamento no realizado R$` = valor dos insumos − realizado dos mesmos `id_lancamento`. Dá **R$ 89.314,68**: são 4 movimentos cujo lançamento no ERP veio com valor nulo e foi para `fExcecoes` na F2 (R$ 71.823,45 em 2024/25 e R$ 17.491,23 em 2025/26).
- Conciliação, conferida até o centavo em cada safra: **insumos comprados − insumos sem lançamento = realizado das contas de insumo** (ex.: 2024/25: 67.126.236,88 − 71.823,45 = 67.054.413,43).

**Decomposição** (pasta *Desvio > Preço x quantidade*), calculada por safra × cultura × insumo nos meses fechados:

```
efeito preço      = valor pago − preço orçado × quantidade comprada        = (preço pago − preço orçado) × qtd comprada
efeito quantidade = preço orçado × (quantidade comprada − quantidade orçada)
quantidade orçada = dose/ha da premissa × área plantada × (orçado da conta nos meses fechados ÷ orçado da conta na safra)
efeito preço + efeito quantidade = insumos comprados − orçado de insumos
```

- A base do realizado é `fInsumos` (a única que tem **quantidade**). O orçado das contas de insumo (1.01 a 1.03) é, por construção, dose × preço × área por safra × cultura × conta. A identidade acima fecha em **± R$ 0,02** por safra e por fazenda: é o arredondamento ao centavo de cada linha mensal do orçamento original.
- A fração "orçado nos meses fechados ÷ orçado da safra" faz a quantidade orçada acompanhar o calendário do orçamento. Na safra 2026/27 entra só a parte orçada até nov/2026.
- Insumo comprado sem premissa: todo o valor entra como efeito quantidade (não havia nada orçado para ele).
- Os efeitos ficam em branco com filtro de atividade ou de centro de custo. O orçado não tem atividade e a movimentação de insumos não tem centro de custo. Use fazenda, cultura, insumo e conta.
- **Cuidado técnico registrado:** no DAX, um valor monetário dividido por um número decimal continua monetário e é arredondado para 4 casas. "Preço pago = valor ÷ quantidade" × 4 milhões de kg errava até R$ 195. Por isso o efeito preço é escrito como `valor − preço orçado × quantidade`, sem dividir.

## 4. Diesel

- `Preço ANP diesel S10 MT` é a média simples do preço médio mensal de revenda da ANP, **sempre MT e S10**, mesmo que haja filtro de UF ou produto. É o único dado real do projeto.
- `Litros de diesel` vem dos apontamentos (`fOperacoes`). `Diesel realizado R$` e `Diesel orçado R$` vêm da conta 2.01.001.
- `Custo do diesel por litro` = diesel realizado ÷ litros. `Preço pago vs ANP S10 MT` mostra quanto a fazenda pagou abaixo (negativo) ou acima da bomba.
- **Litros orçados** não existem no orçamento: o diesel foi orçado em R$. A medida deriva os litros como orçado R$ ÷ preço orçado da premissa `DIESEL` da safra. Com isso vale a identidade `efeito preço + efeito quantidade = diesel realizado − diesel orçado` (meses fechados), conferida em cada safra.

## 5. Como foi validado

Ver [validação-f4.md](validacao-f4.md). Resumo: 55 testes comparam as medidas com contas refeitas em Python direto dos CSVs (`scripts/validacao/conferir_medidas.py`). Também foram rodados de novo `validar_f2.py` e `validar_modelo.ps1`. Tudo OK.

## Catálogo

### Realizado

**Realizado** · formato `"R$" #,0.00`

Custo realizado (lançamentos do ERP já tratados na F2). Não inclui os 9 lançamentos com valor nulo, que ficam em fExcecoes.

<details><summary>DAX</summary>

```dax
SUM ( fRealizado[valor] )
```

</details>

**Realizado (meses fechados)** · formato `"R$" #,0.00`

Realizado só dos meses fechados (até pDataCorte, hoje 30/11/2026, coluna dCalendario[MesFechado]). É a base de comparação com o orçado.

<details><summary>DAX</summary>

```dax
CALCULATE (
    [Realizado],
    KEEPFILTERS ( dCalendario[MesFechado] = TRUE () )
)
```

</details>

**Realizado acumulado safra** · formato `"R$" #,0.00`

Realizado acumulado desde 1º de setembro (início do ano-safra) até a última data do filtro, limitado ao último mês fechado. Em meses ainda não fechados fica em branco.

<details><summary>DAX</summary>

```dax
VAR UltimoDiaFechado =
    CALCULATE (
        MAX ( dCalendario[Data] ),
        REMOVEFILTERS ( dCalendario ),
        dCalendario[MesFechado] = TRUE ()
    )
VAR PrimeiroDia = MIN ( dCalendario[Data] )
VAR UltimoDia = MIN ( MAX ( dCalendario[Data] ), UltimoDiaFechado )
VAR InicioSafra =
    DATE ( IF ( MONTH ( UltimoDia ) >= 9, YEAR ( UltimoDia ), YEAR ( UltimoDia ) - 1 ), 9, 1 )
RETURN
    IF (
        PrimeiroDia <= UltimoDiaFechado,
        CALCULATE ( [Realizado], DATESBETWEEN ( dCalendario[Data], InicioSafra, UltimoDia ) )
    )
```

</details>

**Realizado acumulado safra anterior** · formato `"R$" #,0.00`

O mesmo acumulado, um ano antes: de 1º de setembro da safra anterior até o mesmo dia do ano anterior. Em out/2026 soma set-out/2025.

<details><summary>DAX</summary>

```dax
VAR UltimoDiaFechado =
    CALCULATE (
        MAX ( dCalendario[Data] ),
        REMOVEFILTERS ( dCalendario ),
        dCalendario[MesFechado] = TRUE ()
    )
VAR PrimeiroDia = MIN ( dCalendario[Data] )
VAR UltimoDia = MIN ( MAX ( dCalendario[Data] ), UltimoDiaFechado )
VAR InicioSafra =
    DATE ( IF ( MONTH ( UltimoDia ) >= 9, YEAR ( UltimoDia ), YEAR ( UltimoDia ) - 1 ), 9, 1 )
VAR InicioSafraAnterior = EDATE ( InicioSafra, -12 )
VAR UltimoDiaAnterior = EDATE ( UltimoDia, -12 )
VAR Resultado =
    CALCULATE (
        [Realizado],
        DATESBETWEEN ( dCalendario[Data], InicioSafraAnterior, UltimoDiaAnterior )
    )
RETURN
    IF ( PrimeiroDia <= UltimoDiaFechado, Resultado )
```

</details>

**Realizado safra anterior (mesmo período)** · formato `"R$" #,0.00`

Realizado dos mesmos dias, um ano antes, considerando só os meses fechados do filtro. Na safra em andamento compara set-nov/2026 com set-nov/2025.

<details><summary>DAX</summary>

```dax
VAR DatasFechadas =
    CALCULATETABLE (
        VALUES ( dCalendario[Data] ),
        KEEPFILTERS ( dCalendario[MesFechado] = TRUE () )
    )
RETURN
    CALCULATE ( [Realizado], DATEADD ( DatasFechadas, -1, YEAR ) )
```

</details>

**Variação vs safra anterior R$** · formato `"R$" #,0.00`

Realizado (meses fechados) menos o realizado do mesmo período da safra anterior. Em branco quando não há safra anterior para comparar.

<details><summary>DAX</summary>

```dax
VAR Atual = [Realizado (meses fechados)]
VAR Anterior = [Realizado safra anterior (mesmo período)]
RETURN
    IF ( NOT ISBLANK ( Anterior ), Atual - Anterior )
```

</details>

**Variação vs safra anterior %** · formato `0.0%`

Variação do realizado contra o mesmo período da safra anterior, em %. Usa DIVIDE: sem base, fica em branco.

<details><summary>DAX</summary>

```dax
DIVIDE (
    [Variação vs safra anterior R$],
    [Realizado safra anterior (mesmo período)]
)
```

</details>

### Orçado

**Orçado** · formato `"R$" #,0.00`

Orçamento (grão mensal: mês x conta x centro de custo, ligado pelo dia 01 do mês). Fica em branco se o filtro de datas pega só parte de um mês (por exemplo, um dia), porque o orçado não existe por dia.

<details><summary>DAX</summary>

```dax
IF ( [_Contexto em meses inteiros], SUM ( fOrcado[valor] ) )
```

</details>

**Orçado (meses fechados)** · formato `"R$" #,0.00`

Orçado só dos meses fechados (até pDataCorte). Compara com o realizado sem contar meses que ainda não aconteceram.

<details><summary>DAX</summary>

```dax
CALCULATE (
    [Orçado],
    KEEPFILTERS ( dCalendario[MesFechado] = TRUE () )
)
```

</details>

**Orçado acumulado safra** · formato `"R$" #,0.00`

Orçado acumulado desde 1º de setembro até o fim do período do filtro. É a curva completa da safra, inclusive meses futuros.

<details><summary>DAX</summary>

```dax
VAR UltimoDia = MAX ( dCalendario[Data] )
VAR InicioSafra =
    DATE ( IF ( MONTH ( UltimoDia ) >= 9, YEAR ( UltimoDia ), YEAR ( UltimoDia ) - 1 ), 9, 1 )
RETURN
    CALCULATE ( [Orçado], DATESBETWEEN ( dCalendario[Data], InicioSafra, UltimoDia ) )
```

</details>

**Orçado acumulado safra (meses fechados)** · formato `"R$" #,0.00`

Orçado acumulado desde 1º de setembro, só até o último mês fechado. É o par do Realizado acumulado safra.

<details><summary>DAX</summary>

```dax
VAR UltimoDiaFechado =
    CALCULATE (
        MAX ( dCalendario[Data] ),
        REMOVEFILTERS ( dCalendario ),
        dCalendario[MesFechado] = TRUE ()
    )
VAR PrimeiroDia = MIN ( dCalendario[Data] )
VAR UltimoDia = MIN ( MAX ( dCalendario[Data] ), UltimoDiaFechado )
VAR InicioSafra =
    DATE ( IF ( MONTH ( UltimoDia ) >= 9, YEAR ( UltimoDia ), YEAR ( UltimoDia ) - 1 ), 9, 1 )
RETURN
    IF (
        PrimeiroDia <= UltimoDiaFechado,
        CALCULATE ( [Orçado], DATESBETWEEN ( dCalendario[Data], InicioSafra, UltimoDia ) )
    )
```

</details>

### Desvio

**Desvio R$** · formato `"R$" #,0.00`

Realizado menos orçado, só nos meses fechados. Positivo = gastou mais que o orçado. Em branco quando o filtro pega parte de um mês.

<details><summary>DAX</summary>

```dax
VAR Real = [Realizado (meses fechados)]
VAR Orc = [Orçado (meses fechados)]
RETURN
    IF ( [_Contexto em meses inteiros], Real - Orc )
```

</details>

**Desvio %** · formato `0.0%`

Desvio R$ dividido pelo orçado dos meses fechados. Positivo = acima do orçado. Usa DIVIDE: sem orçado, fica em branco (sem erro de divisão).

<details><summary>DAX</summary>

```dax
DIVIDE ( [Desvio R$], [Orçado (meses fechados)] )
```

</details>

**Desvio acumulado safra R$** · formato `"R$" #,0.00`

Realizado acumulado safra menos orçado acumulado safra, os dois até o último mês fechado.

<details><summary>DAX</summary>

```dax
VAR Real = [Realizado acumulado safra]
VAR Orc = [Orçado acumulado safra (meses fechados)]
RETURN
    IF ( [_Contexto em meses inteiros], Real - Orc )
```

</details>

**Desvio acumulado safra %** · formato `0.0%`

Desvio acumulado safra dividido pelo orçado acumulado safra (meses fechados).

<details><summary>DAX</summary>

```dax
DIVIDE ( [Desvio acumulado safra R$], [Orçado acumulado safra (meses fechados)] )
```

</details>

### Desvio > Preço x quantidade

**Insumos comprados R$** · formato `"R$" #,0.00`

Valor da movimentação de insumos (fInsumos) nos meses fechados. Base da decomposição preço x quantidade. Respeita filtro de conta (dConta) pela conta do cadastro de insumos.

<details><summary>DAX</summary>

```dax
CALCULATE (
    SUM ( fInsumos[valor] ),
    KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ),
    TREATAS ( VALUES ( dConta[cod_conta] ), dInsumo[cod_conta] )
)
```

</details>

**Orçado de insumos R$** · formato `"R$" #,0.00`

Orçado das contas de insumo (sementes, fertilizantes e defensivos, contas 1.01 a 1.03) nos meses fechados, para as contas que aparecem no filtro.

<details><summary>DAX</summary>

```dax
VAR ContasInsumo =
    CALCULATETABLE (
        VALUES ( dInsumo[cod_conta] ),
        TREATAS ( VALUES ( dConta[cod_conta] ), dInsumo[cod_conta] )
    )
RETURN
    CALCULATE ( [Orçado (meses fechados)], TREATAS ( ContasInsumo, dConta[cod_conta] ) )
```

</details>

**Efeito preço insumos R$** · formato `"R$" #,0.00`

Parte do desvio dos insumos causada por preço: (preço pago - preço orçado) x quantidade comprada. Meses fechados, calculado por safra x cultura x insumo. Em branco com filtro de atividade ou de centro de custo (use fazenda e cultura).

<details><summary>DAX</summary>

```dax
VAR InsumosVisiveis =
    CALCULATETABLE (
        VALUES ( dInsumo[cod_insumo] ),
        TREATAS ( VALUES ( dConta[cod_conta] ), dInsumo[cod_conta] )
    )
VAR Grade =
    CROSSJOIN ( VALUES ( dCalendario[AnoSafra] ), VALUES ( dCultura[cod_cultura] ), InsumosVisiveis )
VAR Resultado =
    SUMX (
        Grade,
        VAR Safra = dCalendario[AnoSafra]
        VAR Insumo = dInsumo[cod_insumo]
        VAR QtdReal =
            CALCULATE ( SUM ( fInsumos[quantidade] ), KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ) )
        VAR ValorReal =
            CALCULATE ( SUM ( fInsumos[valor] ), KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ) )
        VAR PrecoOrc =
            CALCULATE (
                MAX ( fPremissas[preco_unitario] ),
                REMOVEFILTERS ( dCalendario ),
                dCalendario[AnoSafra] = Safra,
                TREATAS ( { Insumo }, fPremissas[cod_item] )
            )
        -- (preço pago - preço orçado) x qtd = valor pago - preço orçado x qtd.
        -- Sem dividir valor por quantidade: R$ / número arredonda para 4 casas no DAX.
        RETURN
            IF ( NOT ISBLANK ( PrecoOrc ) && NOT ISBLANK ( QtdReal ), ValorReal - PrecoOrc * QtdReal )
    )
RETURN
    IF ( NOT ( ISFILTERED ( dAtividade ) || ISFILTERED ( dCentroCusto ) ), Resultado )
```

</details>

**Efeito quantidade insumos R$** · formato `"R$" #,0.00`

Parte do desvio dos insumos causada por quantidade (dose x área): (quantidade comprada - quantidade orçada) x preço orçado. Quantidade orçada = dose/ha da premissa x área plantada, proporcional ao orçado da conta nos meses fechados. Efeito preço + efeito quantidade = Insumos comprados R$ - Orçado de insumos R$.

<details><summary>DAX</summary>

```dax
VAR InsumosVisiveis =
    CALCULATETABLE (
        VALUES ( dInsumo[cod_insumo] ),
        TREATAS ( VALUES ( dConta[cod_conta] ), dInsumo[cod_conta] )
    )
VAR Grade =
    CROSSJOIN ( VALUES ( dCalendario[AnoSafra] ), VALUES ( dCultura[cod_cultura] ), InsumosVisiveis )
VAR Resultado =
    SUMX (
        Grade,
        VAR Safra = dCalendario[AnoSafra]
        VAR Insumo = dInsumo[cod_insumo]
        VAR Conta = LOOKUPVALUE ( dInsumo[cod_conta], dInsumo[cod_insumo], Insumo )
        VAR QtdReal =
            CALCULATE ( SUM ( fInsumos[quantidade] ), KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ) )
        VAR ValorReal =
            CALCULATE ( SUM ( fInsumos[valor] ), KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ) )
        VAR PrecoOrc =
            CALCULATE (
                MAX ( fPremissas[preco_unitario] ),
                REMOVEFILTERS ( dCalendario ),
                dCalendario[AnoSafra] = Safra,
                TREATAS ( { Insumo }, fPremissas[cod_item] )
            )
        VAR DoseOrc =
            CALCULATE (
                MAX ( fPremissas[quantidade_por_ha] ),
                REMOVEFILTERS ( dCalendario ),
                dCalendario[AnoSafra] = Safra,
                TREATAS ( { Insumo }, fPremissas[cod_item] )
            )
        VAR AreaSafra =
            CALCULATE ( SUM ( fProducao[area_ha] ), REMOVEFILTERS ( dCalendario ), dCalendario[AnoSafra] = Safra )
        VAR OrcContaPeriodo =
            CALCULATE (
                SUM ( fOrcado[valor] ),
                KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ),
                TREATAS ( { Conta }, dConta[cod_conta] )
            )
        VAR OrcContaSafra =
            CALCULATE (
                SUM ( fOrcado[valor] ),
                REMOVEFILTERS ( dCalendario ),
                dCalendario[AnoSafra] = Safra,
                TREATAS ( { Conta }, dConta[cod_conta] )
            )
        VAR FracaoPeriodo = DIVIDE ( CONVERT ( OrcContaPeriodo, DOUBLE ), CONVERT ( OrcContaSafra, DOUBLE ) )
        VAR QtdOrc = DoseOrc * AreaSafra * FracaoPeriodo
        RETURN
            SWITCH (
                TRUE (),
                ISBLANK ( ValorReal ) && ( ISBLANK ( QtdOrc ) || QtdOrc = 0 ), BLANK (),
                ISBLANK ( PrecoOrc ), ValorReal,
                PrecoOrc * QtdReal - PrecoOrc * QtdOrc
            )
    )
RETURN
    IF ( NOT ( ISFILTERED ( dAtividade ) || ISFILTERED ( dCentroCusto ) ), Resultado )
```

</details>

**Insumos sem lançamento no realizado R$** · formato `"R$" #,0.00`

Conciliação entre a movimentação de insumos (fInsumos) e o ERP (fRealizado): valor de insumos cujo lançamento não está no realizado (valor nulo no ERP, enviado para fExcecoes). Usa TREATAS pelo id_lancamento, sem relacionamento físico entre as duas fatos.

<details><summary>DAX</summary>

```dax
VAR ValorInsumos = SUM ( fInsumos[valor] )
VAR ValorNoRealizado =
    CALCULATE (
        SUM ( fRealizado[valor] ),
        REMOVEFILTERS (),
        TREATAS ( VALUES ( fInsumos[id_lancamento] ), fRealizado[id_lancamento] )
    )
RETURN
    ValorInsumos - ValorNoRealizado
```

</details>

### Por hectare

**Área plantada (ha)** · formato `#,0.0 "ha"`

Área plantada por cultura na safra (fProducao). Talhão com soja e milho 2ª safra soma as duas áreas. Lida sempre no nível da safra, mesmo com filtro de mês. Com várias safras no filtro, soma os hectares de cada safra.

<details><summary>DAX</summary>

```dax
CALCULATE (
    SUM ( fProducao[area_ha] ),
    REMOVEFILTERS ( dCalendario ),
    VALUES ( dCalendario[AnoSafra] )
)
```

</details>

**Área física (ha)** · formato `#,0.0 "ha"`

Área física dos talhões (dTalhao), sem contar duas vezes o talhão com soja e milho.

<details><summary>DAX</summary>

```dax
SUM ( dTalhao[area_ha] )
```

</details>

**Realizado direto** · formato `"R$" #,0.00`

Realizado só dos centros de custo produtivos (soja e milho de cada fazenda). Sem frota, administração e SEM CADASTRO.

<details><summary>DAX</summary>

```dax
CALCULATE ( [Realizado], KEEPFILTERS ( dCentroCusto[tipo_cc] = "Produtivo" ) )
```

</details>

**Orçado direto** · formato `"R$" #,0.00`

Orçado só dos centros de custo produtivos (soja e milho de cada fazenda).

<details><summary>DAX</summary>

```dax
CALCULATE ( [Orçado], KEEPFILTERS ( dCentroCusto[tipo_cc] = "Produtivo" ) )
```

</details>

**Realizado direto por ha** · formato `"R$" #,0.00" /ha"`

Realizado direto dividido pela área plantada. Em branco com filtro de talhão ou de centro de custo (o ERP não lança custo por talhão).

<details><summary>DAX</summary>

```dax
IF (
    NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dCentroCusto ) ),
    DIVIDE ( [Realizado direto], [Área plantada (ha)] )
)
```

</details>

**Orçado direto por ha** · formato `"R$" #,0.00" /ha"`

Orçado direto dividido pela área plantada. Em branco com filtro de talhão ou de centro de custo.

<details><summary>DAX</summary>

```dax
IF (
    NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dCentroCusto ) ),
    DIVIDE ( [Orçado direto], [Área plantada (ha)] )
)
```

</details>

**Realizado com rateio por ha** · formato `"R$" #,0.00" /ha"`

Custo total por hectare plantado (direto + frota e administração rateadas). Em branco com filtro de talhão ou de centro de custo.

<details><summary>DAX</summary>

```dax
IF (
    NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dCentroCusto ) ),
    DIVIDE ( [Realizado com rateio], [Área plantada (ha)] )
)
```

</details>

**Orçado com rateio por ha** · formato `"R$" #,0.00" /ha"`

Orçado total por hectare plantado (direto + frota e administração rateadas). Em branco com filtro de talhão ou de centro de custo.

<details><summary>DAX</summary>

```dax
IF (
    NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dCentroCusto ) ),
    DIVIDE ( [Orçado com rateio], [Área plantada (ha)] )
)
```

</details>

**Insumos por ha** · formato `"R$" #,0.00" /ha"`

Valor dos insumos aplicados (fInsumos) por hectare plantado. Funciona também por talhão, porque a movimentação de insumos tem talhão.

<details><summary>DAX</summary>

```dax
IF (
    NOT ISFILTERED ( dCentroCusto ),
    DIVIDE ( SUM ( fInsumos[valor] ), [Área plantada (ha)] )
)
```

</details>

### Por hectare > Rateio

**Custo indireto rateado (realizado)** · formato `"R$" #,0.00`

Medida separada de rateio. Parte da frota e da administração que cabe a cada fazenda e cultura. Frota de cada fazenda: pela área plantada de cada cultura na fazenda. Administração central: entre fazendas pela área física, depois entre culturas pela área plantada. Critérios do cadastro (criterio_rateio).

<details><summary>DAX</summary>

```dax
VAR Grade =
    CROSSJOIN (
        VALUES ( dCalendario[AnoSafra] ),
        CALCULATETABLE (
            SUMMARIZE ( dCentroCusto, dCentroCusto[cod_fazenda], dCentroCusto[cod_cultura] ),
            KEEPFILTERS ( dCentroCusto[tipo_cc] = "Produtivo" )
        )
    )
RETURN
    SUMX (
        Grade,
        VAR Safra = dCalendario[AnoSafra]
        VAR Fazenda = dCentroCusto[cod_fazenda]
        VAR Cultura = dCentroCusto[cod_cultura]
        VAR AreaCultura =
            CALCULATE (
                SUM ( fProducao[area_ha] ),
                REMOVEFILTERS ( dCalendario ), dCalendario[AnoSafra] = Safra,
                REMOVEFILTERS ( dTalhao ), REMOVEFILTERS ( dFazenda ), REMOVEFILTERS ( dCultura ),
                dFazenda[cod_fazenda] = Fazenda, dCultura[cod_cultura] = Cultura
            )
        VAR AreaFazenda =
            CALCULATE (
                SUM ( fProducao[area_ha] ),
                REMOVEFILTERS ( dCalendario ), dCalendario[AnoSafra] = Safra,
                REMOVEFILTERS ( dTalhao ), REMOVEFILTERS ( dFazenda ), REMOVEFILTERS ( dCultura ),
                dFazenda[cod_fazenda] = Fazenda
            )
        VAR AreaFisicaFazenda =
            CALCULATE (
                SUM ( dTalhao[area_ha] ),
                REMOVEFILTERS ( dTalhao ), REMOVEFILTERS ( dFazenda ),
                dFazenda[cod_fazenda] = Fazenda
            )
        VAR AreaFisicaTotal =
            CALCULATE ( SUM ( dTalhao[area_ha] ), REMOVEFILTERS ( dTalhao ), REMOVEFILTERS ( dFazenda ) )
        VAR Frota =
            CALCULATE (
                [Realizado],
                REMOVEFILTERS ( dCentroCusto ), REMOVEFILTERS ( dFazenda ), REMOVEFILTERS ( dCultura ),
                dCentroCusto[cod_fazenda] = Fazenda, dCentroCusto[tipo_cc] = "Indireto (frota)"
            )
        VAR Adm =
            CALCULATE (
                [Realizado],
                REMOVEFILTERS ( dCentroCusto ), REMOVEFILTERS ( dFazenda ), REMOVEFILTERS ( dCultura ),
                dCentroCusto[tipo_cc] = "Administrativo"
            )
        RETURN
            ( Frota + Adm * DIVIDE ( AreaFisicaFazenda, AreaFisicaTotal ) ) * DIVIDE ( AreaCultura, AreaFazenda )
    )
```

</details>

**Custo indireto rateado (orçado)** · formato `"R$" #,0.00`

Mesmo rateio do Custo indireto rateado (realizado), aplicado ao orçado da frota e da administração.

<details><summary>DAX</summary>

```dax
VAR Grade =
    CROSSJOIN (
        VALUES ( dCalendario[AnoSafra] ),
        CALCULATETABLE (
            SUMMARIZE ( dCentroCusto, dCentroCusto[cod_fazenda], dCentroCusto[cod_cultura] ),
            KEEPFILTERS ( dCentroCusto[tipo_cc] = "Produtivo" )
        )
    )
RETURN
    SUMX (
        Grade,
        VAR Safra = dCalendario[AnoSafra]
        VAR Fazenda = dCentroCusto[cod_fazenda]
        VAR Cultura = dCentroCusto[cod_cultura]
        VAR AreaCultura =
            CALCULATE (
                SUM ( fProducao[area_ha] ),
                REMOVEFILTERS ( dCalendario ), dCalendario[AnoSafra] = Safra,
                REMOVEFILTERS ( dTalhao ), REMOVEFILTERS ( dFazenda ), REMOVEFILTERS ( dCultura ),
                dFazenda[cod_fazenda] = Fazenda, dCultura[cod_cultura] = Cultura
            )
        VAR AreaFazenda =
            CALCULATE (
                SUM ( fProducao[area_ha] ),
                REMOVEFILTERS ( dCalendario ), dCalendario[AnoSafra] = Safra,
                REMOVEFILTERS ( dTalhao ), REMOVEFILTERS ( dFazenda ), REMOVEFILTERS ( dCultura ),
                dFazenda[cod_fazenda] = Fazenda
            )
        VAR AreaFisicaFazenda =
            CALCULATE (
                SUM ( dTalhao[area_ha] ),
                REMOVEFILTERS ( dTalhao ), REMOVEFILTERS ( dFazenda ),
                dFazenda[cod_fazenda] = Fazenda
            )
        VAR AreaFisicaTotal =
            CALCULATE ( SUM ( dTalhao[area_ha] ), REMOVEFILTERS ( dTalhao ), REMOVEFILTERS ( dFazenda ) )
        VAR Frota =
            CALCULATE (
                [Orçado],
                REMOVEFILTERS ( dCentroCusto ), REMOVEFILTERS ( dFazenda ), REMOVEFILTERS ( dCultura ),
                dCentroCusto[cod_fazenda] = Fazenda, dCentroCusto[tipo_cc] = "Indireto (frota)"
            )
        VAR Adm =
            CALCULATE (
                [Orçado],
                REMOVEFILTERS ( dCentroCusto ), REMOVEFILTERS ( dFazenda ), REMOVEFILTERS ( dCultura ),
                dCentroCusto[tipo_cc] = "Administrativo"
            )
        RETURN
            ( Frota + Adm * DIVIDE ( AreaFisicaFazenda, AreaFisicaTotal ) ) * DIVIDE ( AreaCultura, AreaFazenda )
    )
```

</details>

**Realizado com rateio** · formato `"R$" #,0.00`

Realizado direto (inclui SEM CADASTRO, para nada sumir) mais a parte rateada da frota e da administração. No total, é igual ao Realizado.

<details><summary>DAX</summary>

```dax
VAR Direto =
    CALCULATE ( [Realizado], KEEPFILTERS ( dCentroCusto[tipo_cc] IN { "Produtivo", "SEM CADASTRO" } ) )
RETURN
    Direto + [Custo indireto rateado (realizado)]
```

</details>

**Orçado com rateio** · formato `"R$" #,0.00`

Orçado direto mais a parte rateada do orçado da frota e da administração. No total, é igual ao Orçado.

<details><summary>DAX</summary>

```dax
VAR Direto =
    CALCULATE ( [Orçado], KEEPFILTERS ( dCentroCusto[tipo_cc] IN { "Produtivo", "SEM CADASTRO" } ) )
RETURN
    Direto + [Custo indireto rateado (orçado)]
```

</details>

### Produção

**Produção realizada (sc)** · formato `#,0 "sc"`

Produção colhida em sacas de 60 kg. Só aparece quando o filtro de datas cobre safras inteiras (a produção é da safra, não do mês).

<details><summary>DAX</summary>

```dax
IF ( [_Contexto em safras inteiras], SUM ( fProducao[producao_realizada_sc] ) )
```

</details>

**Produção orçada (sc)** · formato `#,0 "sc"`

Área plantada x produtividade orçada, em sacas. Só com safras inteiras no filtro.

<details><summary>DAX</summary>

```dax
IF (
    [_Contexto em safras inteiras],
    SUMX ( fProducao, fProducao[area_ha] * fProducao[produtividade_orcada_sc_ha] )
)
```

</details>

**Área colhida (ha)** · formato `#,0.0 "ha"`

Área dos talhões que já têm produção registrada. Só com safras inteiras no filtro.

<details><summary>DAX</summary>

```dax
IF (
    [_Contexto em safras inteiras],
    CALCULATE ( SUM ( fProducao[area_ha] ), NOT ISBLANK ( fProducao[producao_realizada_sc] ) )
)
```

</details>

**Produtividade realizada (sc/ha)** · formato `#,0.0 "sc/ha"`

Produção realizada dividida pela área colhida. Só para uma cultura por vez (saca de soja e saca de milho não se somam).

<details><summary>DAX</summary>

```dax
IF (
    HASONEVALUE ( dCultura[cod_cultura] ),
    DIVIDE ( [Produção realizada (sc)], [Área colhida (ha)] )
)
```

</details>

**Produtividade orçada (sc/ha)** · formato `#,0.0 "sc/ha"`

Produção orçada dividida pela área plantada. Só para uma cultura por vez e safras inteiras.

<details><summary>DAX</summary>

```dax
IF (
    HASONEVALUE ( dCultura[cod_cultura] ) && [_Contexto em safras inteiras],
    DIVIDE ( [Produção orçada (sc)], SUM ( fProducao[area_ha] ) )
)
```

</details>

**Custo direto por saca** · formato `"R$" #,0.00" /sc"`

Realizado direto dividido pela produção colhida. Uma cultura por vez, safras inteiras e já colhidas. Em branco com filtro de talhão ou de centro de custo.

<details><summary>DAX</summary>

```dax
IF (
    HASONEVALUE ( dCultura[cod_cultura] )
        && NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dCentroCusto ) ),
    DIVIDE ( [Realizado direto], [Produção realizada (sc)] )
)
```

</details>

**Custo total por saca (com rateio)** · formato `"R$" #,0.00" /sc"`

Realizado com rateio (direto + frota e administração) dividido pela produção colhida. Uma cultura por vez, safras inteiras e já colhidas.

<details><summary>DAX</summary>

```dax
IF (
    HASONEVALUE ( dCultura[cod_cultura] )
        && NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dCentroCusto ) ),
    DIVIDE ( [Realizado com rateio], [Produção realizada (sc)] )
)
```

</details>

### Diesel

**Preço ANP diesel S10 MT** · formato `"R$" #,0.000" /l"`

Média simples do preço médio mensal de revenda da ANP, diesel S10, Mato Grosso, nos meses do filtro. Fonte: ANP (dado público). É sempre MT e S10, mesmo com filtro de UF ou produto.

<details><summary>DAX</summary>

```dax
CALCULATE (
    AVERAGE ( fPrecoDiesel[preco_medio_revenda] ),
    fPrecoDiesel[uf] = "MT",
    fPrecoDiesel[produto] = "Diesel S10"
)
```

</details>

**Litros de diesel** · formato `#,0 "l"`

Litros de diesel apontados nas operações de campo (fOperacoes).

<details><summary>DAX</summary>

```dax
SUM ( fOperacoes[litros_diesel] )
```

</details>

**Diesel realizado R$** · formato `"R$" #,0.00`

Realizado da conta 2.01.001 (Diesel S10).

<details><summary>DAX</summary>

```dax
CALCULATE ( [Realizado], KEEPFILTERS ( dConta[cod_conta] = "2.01.001" ) )
```

</details>

**Diesel orçado R$** · formato `"R$" #,0.00`

Orçado da conta 2.01.001 (Diesel S10).

<details><summary>DAX</summary>

```dax
CALCULATE ( [Orçado], KEEPFILTERS ( dConta[cod_conta] = "2.01.001" ) )
```

</details>

**Custo do diesel por litro** · formato `"R$" #,0.000" /l"`

Diesel realizado R$ dividido pelos litros apontados (preço médio pago). Em branco com filtro de talhão, atividade ou centro de custo (o valor do ERP não tem talhão nem atividade).

<details><summary>DAX</summary>

```dax
IF (
    NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dAtividade ) || ISFILTERED ( dCentroCusto ) ),
    DIVIDE ( [Diesel realizado R$], [Litros de diesel] )
)
```

</details>

**Preço pago vs ANP S10 MT (R$/l)** · formato `"R$" #,0.000" /l"`

Custo do diesel por litro menos o preço médio de revenda ANP (S10, MT) no mesmo período. Negativo = a fazenda pagou menos que a bomba.

<details><summary>DAX</summary>

```dax
VAR Pago = [Custo do diesel por litro]
VAR Anp = [Preço ANP diesel S10 MT]
RETURN
    IF ( NOT ISBLANK ( Pago ) && NOT ISBLANK ( Anp ), Pago - Anp )
```

</details>

**Diesel por ha** · formato `#,0.0 "l/ha"`

Litros de diesel apontados por hectare plantado. Funciona também por talhão.

<details><summary>DAX</summary>

```dax
DIVIDE ( [Litros de diesel], [Área plantada (ha)] )
```

</details>

**Litros orçados (meses fechados)** · formato `#,0 "l"`

Orçado do diesel nos meses fechados dividido pelo preço orçado da safra (premissa DIESEL de fPremissas).

<details><summary>DAX</summary>

```dax
VAR Resultado =
    SUMX (
        VALUES ( dCalendario[AnoSafra] ),
        VAR Safra = dCalendario[AnoSafra]
        VAR PrecoOrc =
            CALCULATE (
                AVERAGE ( fPremissas[preco_unitario] ),
                REMOVEFILTERS ( dCalendario ), dCalendario[AnoSafra] = Safra,
                fPremissas[cod_item] = "DIESEL"
            )
        VAR Orc = CALCULATE ( [Diesel orçado R$], KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ) )
        RETURN
            DIVIDE ( Orc, PrecoOrc )
    )
RETURN
    IF ( NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dAtividade ) || ISFILTERED ( dCentroCusto ) ), Resultado )
```

</details>

**Efeito preço diesel R$** · formato `"R$" #,0.00`

Parte do desvio do diesel causada por preço: (preço pago por litro - preço orçado) x litros apontados. Meses fechados. Efeito preço + efeito quantidade = diesel realizado - diesel orçado.

<details><summary>DAX</summary>

```dax
VAR Resultado =
    SUMX (
        VALUES ( dCalendario[AnoSafra] ),
        VAR Safra = dCalendario[AnoSafra]
        VAR PrecoOrc =
            CALCULATE (
                AVERAGE ( fPremissas[preco_unitario] ),
                REMOVEFILTERS ( dCalendario ), dCalendario[AnoSafra] = Safra,
                fPremissas[cod_item] = "DIESEL"
            )
        VAR Litros = CALCULATE ( [Litros de diesel], KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ) )
        VAR Valor = CALCULATE ( [Diesel realizado R$], KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ) )
        RETURN
            IF ( NOT ISBLANK ( PrecoOrc ), Valor - PrecoOrc * Litros )
    )
RETURN
    IF ( NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dAtividade ) || ISFILTERED ( dCentroCusto ) ), Resultado )
```

</details>

**Efeito quantidade diesel R$** · formato `"R$" #,0.00`

Parte do desvio do diesel causada por litros: (litros apontados - litros orçados) x preço orçado. Meses fechados.

<details><summary>DAX</summary>

```dax
VAR Resultado =
    SUMX (
        VALUES ( dCalendario[AnoSafra] ),
        VAR Safra = dCalendario[AnoSafra]
        VAR PrecoOrc =
            CALCULATE (
                AVERAGE ( fPremissas[preco_unitario] ),
                REMOVEFILTERS ( dCalendario ), dCalendario[AnoSafra] = Safra,
                fPremissas[cod_item] = "DIESEL"
            )
        VAR Litros = CALCULATE ( [Litros de diesel], KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ) )
        VAR Orc = CALCULATE ( [Diesel orçado R$], KEEPFILTERS ( dCalendario[MesFechado] = TRUE () ) )
        RETURN
            IF ( NOT ISBLANK ( PrecoOrc ), PrecoOrc * Litros - Orc )
    )
RETURN
    IF ( NOT ( ISFILTERED ( dTalhao ) || ISFILTERED ( dAtividade ) || ISFILTERED ( dCentroCusto ) ), Resultado )
```

</details>

### Auxiliares

**_Contexto em meses inteiros** (oculta) · formato `—`

Auxiliar. VERDADEIRO quando o filtro de datas cobre só meses inteiros. O orçado tem grão mensal e não pode ser lido por dia.

<details><summary>DAX</summary>

```dax
VAR DiasNoContexto = COUNTROWS ( dCalendario )
VAR DiasDosMesesInteiros =
    CALCULATE (
        COUNTROWS ( dCalendario ),
        REMOVEFILTERS ( dCalendario ),
        VALUES ( dCalendario[InicioMes] )
    )
RETURN
    DiasNoContexto = DiasDosMesesInteiros
```

</details>

**_Contexto em safras inteiras** (oculta) · formato `—`

Auxiliar. VERDADEIRO quando o filtro de datas cobre só safras inteiras (set-ago). Produção e premissas têm grão de safra.

<details><summary>DAX</summary>

```dax
VAR DiasNoContexto = COUNTROWS ( dCalendario )
VAR DiasDasSafrasInteiras =
    CALCULATE (
        COUNTROWS ( dCalendario ),
        REMOVEFILTERS ( dCalendario ),
        VALUES ( dCalendario[AnoSafra] )
    )
RETURN
    DiasNoContexto = DiasDasSafrasInteiras
```

</details>
