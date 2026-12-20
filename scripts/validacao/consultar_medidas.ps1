<#
.SYNOPSIS
  Roda as medidas da tabela _Medidas (F4) no modelo aberto no Power BI Desktop e grava os resultados
  num .tsv (teste, chave, valor), para o conferir_medidas.py comparar com contas feitas direto nos CSVs.

.DESCRIPTION
  1. Abra FazendaModelo.pbip no Power BI Desktop, com os dados carregados.
  2. Rode este script (só lê: consultas EVALUATE, nada é gravado no modelo).
  3. Rode: python scripts/validacao/conferir_medidas.py <arquivo .tsv>

.EXAMPLE
  .\scripts\validacao\consultar_medidas.ps1 -Saida "$env:TEMP\medidas_f4.tsv"
#>
param(
    [string]$Saida = (Join-Path $env:TEMP "medidas_f4.tsv"),
    [string]$PastaDesktop = "C:\Program Files\Microsoft Power BI Desktop\bin"
)
$ErrorActionPreference = "Stop"
Add-Type -Path "$PastaDesktop\Microsoft.PowerBI.AdomdClient.dll"

$arquivoPorta = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" -Recurse -Filter msmdsrv.port.txt |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $arquivoPorta) { throw "Nenhum Power BI Desktop aberto com modelo carregado." }
$porta = (Get-Content $arquivoPorta.FullName -Encoding Unicode).Trim()

# Cada consulta devolve colunas-chave e, por último, o valor da medida.
# Chave "-" = consulta de uma linha só (ROW).
$consultas = [ordered]@{
    "realizado_safra"          = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Realizado] )'
    "orcado_safra"             = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Orçado] )'
    "realizado_total"          = 'ROW ( "v", [Realizado] )'
    "orcado_total"             = 'ROW ( "v", [Orçado] )'
    "realizado_fechado_safra"  = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Realizado (meses fechados)] )'
    "orcado_fechado_safra"     = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Orçado (meses fechados)] )'
    "desvio_safra"             = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Desvio R$] )'
    "desvio_pct_safra"         = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Desvio %] )'
    "desvio_safra_conta"       = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dConta[cod_conta], "v", [Desvio R$] )'
    "desvio_safra_cc"          = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCentroCusto[cod_cc], "v", [Desvio R$] )'
    "realizado_acum_mes"       = 'SUMMARIZECOLUMNS ( dCalendario[InicioMes], "v", [Realizado acumulado safra] )'
    "realizado_acum_ant_mes"   = 'SUMMARIZECOLUMNS ( dCalendario[InicioMes], "v", [Realizado acumulado safra anterior] )'
    "orcado_acum_mes"          = 'SUMMARIZECOLUMNS ( dCalendario[InicioMes], "v", [Orçado acumulado safra] )'
    "orcado_acum_fech_mes"     = 'SUMMARIZECOLUMNS ( dCalendario[InicioMes], "v", [Orçado acumulado safra (meses fechados)] )'
    "safra_anterior_safra"     = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Realizado safra anterior (mesmo período)] )'
    "variacao_ant_safra"       = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Variação vs safra anterior R$] )'
    "orcado_um_dia"            = 'CALCULATETABLE ( ROW ( "v", [Orçado] ), dCalendario[Data] = DATE ( 2025, 10, 15 ) )'
    "desvio_um_dia"            = 'CALCULATETABLE ( ROW ( "v", [Desvio R$] ), dCalendario[Data] = DATE ( 2025, 10, 15 ) )'
    "orcado_mes_inteiro"       = 'CALCULATETABLE ( ROW ( "v", [Orçado] ), dCalendario[InicioMes] = DATE ( 2025, 10, 1 ) )'
    "realizado_com_rateio_tot" = 'ROW ( "v", [Realizado com rateio] )'
    "orcado_com_rateio_tot"    = 'ROW ( "v", [Orçado com rateio] )'
    "realizado_com_rateio_safra" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Realizado com rateio] )'
    "area_plantada_safra_cult" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCultura[cod_cultura], "v", [Área plantada (ha)] )'
    "direto_ha_safra_cult"     = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCultura[cod_cultura], "v", [Realizado direto por ha] )'
    "rateio_real_safra_faz_cult" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dFazenda[cod_fazenda], dCultura[cod_cultura], "v", [Custo indireto rateado (realizado)] )'
    "com_rateio_ha_safra_cult" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCultura[cod_cultura], "v", [Realizado com rateio por ha] )'
    "orc_com_rateio_ha_safra_cult" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCultura[cod_cultura], "v", [Orçado com rateio por ha] )'
    "producao_safra_cult"      = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCultura[cod_cultura], "v", [Produção realizada (sc)] )'
    "produtiv_real_safra_cult" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCultura[cod_cultura], "v", [Produtividade realizada (sc/ha)] )'
    "produtiv_orc_safra_cult"  = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCultura[cod_cultura], "v", [Produtividade orçada (sc/ha)] )'
    "custo_total_sc_safra_cult" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCultura[cod_cultura], "v", [Custo total por saca (com rateio)] )'
    "producao_um_mes"          = 'CALCULATETABLE ( ROW ( "v", [Produção realizada (sc)] ), dCalendario[InicioMes] = DATE ( 2025, 3, 1 ) )'
    "insumos_comprados_safra"  = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Insumos comprados R$] )'
    "insumos_comprados_safra_conta" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dConta[cod_conta], "v", [Insumos comprados R$] )'
    "orcado_insumos_safra"     = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Orçado de insumos R$] )'
    "efeito_preco_ins_safra"   = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Efeito preço insumos R$] )'
    "efeito_qtd_ins_safra"     = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Efeito quantidade insumos R$] )'
    "identidade_ins_safra_faz" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dFazenda[cod_fazenda], "v", [Insumos comprados R$] - [Orçado de insumos R$] - [Efeito preço insumos R$] - [Efeito quantidade insumos R$] )'
    "identidade_ins_safra_cult_conta" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], dCultura[cod_cultura], dConta[cod_conta], "v", [Insumos comprados R$] - [Orçado de insumos R$] - [Efeito preço insumos R$] - [Efeito quantidade insumos R$] )'
    "conciliacao_insumos_erp_safra" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Insumos comprados R$] - CALCULATE ( [Insumos sem lançamento no realizado R$], dCalendario[MesFechado] = TRUE () ) - CALCULATE ( [Realizado (meses fechados)], TREATAS ( CALCULATETABLE ( VALUES ( dInsumo[cod_conta] ) ), dConta[cod_conta] ) ) )'
    "insumos_sem_lancamento"   = 'ROW ( "v", [Insumos sem lançamento no realizado R$] )'
    "anp_s10_mt_safra"         = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Preço ANP diesel S10 MT] )'
    "litros_safra"             = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Litros de diesel] )'
    "diesel_real_safra"        = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Diesel realizado R$] )'
    "efeito_preco_diesel_safra" = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Efeito preço diesel R$] )'
    "efeito_qtd_diesel_safra"  = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", [Efeito quantidade diesel R$] )'
    "identidade_diesel_safra"  = 'SUMMARIZECOLUMNS ( dCalendario[AnoSafra], "v", CALCULATE ( [Diesel realizado R$] - [Diesel orçado R$], dCalendario[MesFechado] = TRUE () ) - [Efeito preço diesel R$] - [Efeito quantidade diesel R$] )'
}

$conexao = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$porta")
$conexao.Open()
$inv = [Globalization.CultureInfo]::InvariantCulture
$texto = New-Object Text.StringBuilder
[void]$texto.AppendLine("teste`tchave`tvalor")
foreach ($nome in $consultas.Keys) {
    $cmd = $conexao.CreateCommand()
    $cmd.CommandText = "EVALUATE " + $consultas[$nome]
    $leitor = $cmd.ExecuteReader()
    $n = 0
    while ($leitor.Read()) {
        $partes = @(for ($i = 0; $i -lt $leitor.FieldCount; $i++) {
            $v = $leitor.GetValue($i)
            if ($v -is [DBNull] -or $null -eq $v) { '' }
            elseif ($v -is [datetime]) { $v.ToString('yyyy-MM-dd') }
            elseif ($v -is [double]) { $v.ToString('R', $inv) }
            elseif ($v -is [IFormattable]) { $v.ToString($null, $inv) }
            else { [string]$v }
        })
        $chave = if ($leitor.FieldCount -gt 1) { ($partes[0..($leitor.FieldCount - 2)] -join '|') } else { '-' }
        [void]$texto.AppendLine("$nome`t$chave`t$($partes[-1])")
        $n++
    }
    $leitor.Close()
    if ($n -eq 0) { [void]$texto.AppendLine("$nome`t-`t") }
}
$conexao.Close()
[IO.File]::WriteAllText($Saida, $texto.ToString(), (New-Object Text.UTF8Encoding($false)))
Write-Host "Pronto: $Saida ($($consultas.Count) consultas)"
