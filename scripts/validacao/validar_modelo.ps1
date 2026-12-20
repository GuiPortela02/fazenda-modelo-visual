<#
.SYNOPSIS
  Valida o modelo semantico da F3 (relacionamentos, ambiguidade, integridade das chaves e propagacao de filtros)
  no modelo aberto no Power BI Desktop.

.DESCRIPTION
  1. Abra FazendaModelo.pbip no Power BI Desktop e deixe aberto (so este arquivo), ja com os dados carregados.
  2. Rode este script. Ele NAO altera o modelo: so le (TOM) e roda consultas DAX de teste (EVALUATE).
     Nenhuma medida e criada no modelo (as medidas de negocio sao da F4).

  Testes:
    A. Relacionamentos: todos ativos, muitos-para-um, filtro em direcao unica (nenhum bidirecional).
    B. Ambiguidade: nenhum par (tabela de origem, tabela de destino) com mais de um caminho de filtro.
    C. Integridade: nenhuma chave de fato/dimensao sem par na tabela do lado "um" (o membro SEM CADASTRO conta como par).
    D. Propagacao: a soma agrupada por cada dimensao relacionada e igual ao total (nada some, nada duplica, nenhum grupo em branco).
    E. Conferencias de negocio (totais por safra e mes fechado).

.EXAMPLE
  .\scripts\validacao\validar_modelo.ps1 -SaidaMd "$env:TEMP\validacao_modelo.md"
#>
param(
    [string]$PastaDesktop = "C:\Program Files\Microsoft Power BI Desktop\bin",
    [string]$SaidaMd = ""
)
$ErrorActionPreference = "Stop"
Add-Type -Path "$PastaDesktop\Microsoft.AnalysisServices.Server.Tabular.Json.dll" -ErrorAction SilentlyContinue
Add-Type -Path "$PastaDesktop\Microsoft.PowerBI.Tabular.dll"
Add-Type -Path "$PastaDesktop\Microsoft.PowerBI.AdomdClient.dll"

$arquivoPorta = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" -Recurse -Filter msmdsrv.port.txt |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $arquivoPorta) { throw "Nenhum Power BI Desktop aberto com modelo carregado." }
$porta = (Get-Content $arquivoPorta.FullName -Encoding Unicode).Trim()
$servidor = New-Object Microsoft.AnalysisServices.Tabular.Server
$servidor.Connect("localhost:$porta")
$modelo = $servidor.Databases[0].Model
$conexao = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$porta")
$conexao.Open()

$inv = [Globalization.CultureInfo]::InvariantCulture
$linhasMd = New-Object System.Collections.Generic.List[string]
$falhas = 0
function Registrar($grupo, $teste, $ok, $detalhe) {
    $marca = if ($ok) { "OK" } else { "FALHOU"; $script:falhas++ }
    Write-Host ("[{0}] {1} | {2} | {3}" -f $marca, $grupo, $teste, $detalhe)
    $script:linhasMd.Add("| $grupo | $teste | $marca | $detalhe |")
}
function Dax($consulta) {
    $cmd = $conexao.CreateCommand(); $cmd.CommandText = $consulta
    $leitor = $cmd.ExecuteReader(); $linhas = @()
    while ($leitor.Read()) { $linhas += , @(for ($i = 0; $i -lt $leitor.FieldCount; $i++) { $leitor.GetValue($i) }) }
    $leitor.Close(); return , $linhas
}
function Escalar($consulta) { $r = Dax $consulta; if ($r.Count -eq 0) { return $null }; $v = $r[0][0]; if ($v -is [DBNull]) { return $null } else { return $v } }

# ---------- A. Relacionamentos
$rels = @($modelo.Relationships)
$ativos = @($rels | Where-Object { $_.IsActive }).Count
$bidi = @($rels | Where-Object { $_.CrossFilteringBehavior -ne [Microsoft.AnalysisServices.Tabular.CrossFilteringBehavior]::OneDirection }).Count
$mn = @($rels | Where-Object { $_.FromCardinality -ne [Microsoft.AnalysisServices.Tabular.RelationshipEndCardinality]::Many -or $_.ToCardinality -ne [Microsoft.AnalysisServices.Tabular.RelationshipEndCardinality]::One }).Count
Registrar "A" "Relacionamentos no modelo" ($rels.Count -eq 24) "$($rels.Count) (esperado 24)"
Registrar "A" "Todos ativos" ($ativos -eq $rels.Count) "$ativos de $($rels.Count) ativos"
Registrar "A" "Nenhum bidirecional" ($bidi -eq 0) "$bidi bidirecionais"
Registrar "A" "Todos muitos-para-um" ($mn -eq 0) "$mn fora do padrao"

# ---------- B. Ambiguidade (caminhos de filtro: do lado "um" para o lado "muitos")
$arestas = @{}
foreach ($r in $rels) {
    $de = $r.ToTable.Name; $para = $r.FromTable.Name
    if (-not $arestas.ContainsKey($de)) { $arestas[$de] = @() }
    $arestas[$de] += $para
}
function ContaCaminhos($origem, $destino, $visitados) {
    if ($origem -eq $destino) { return 1 }
    $n = 0
    if ($arestas.ContainsKey($origem)) { foreach ($v in $arestas[$origem]) { if ($visitados -notcontains $v) { $n += ContaCaminhos $v $destino ($visitados + $v) } } }
    return $n
}
$ambiguos = @()
foreach ($o in $modelo.Tables.Name) { foreach ($d in $modelo.Tables.Name) { if ($o -ne $d) { $c = ContaCaminhos $o $d @($o); if ($c -gt 1) { $ambiguos += "$o->$d ($c)" } } } }
Registrar "B" "Pares com mais de um caminho de filtro" ($ambiguos.Count -eq 0) $(if ($ambiguos.Count -eq 0) { "nenhum" } else { $ambiguos -join "; " })

# ---------- C. Integridade das chaves
foreach ($r in $rels) {
    $f = $r.FromTable.Name; $fc = $r.FromColumn.Name; $d = $r.ToTable.Name; $dc = $r.ToColumn.Name
    $faltando = Escalar "EVALUATE ROW(""n"", COUNTROWS(EXCEPT(VALUES('$f'[$fc]), VALUES('$d'[$dc]))))"
    $linhas = Escalar "EVALUATE ROW(""n"", COUNTROWS('$f'))"
    $dupl = Escalar "EVALUATE ROW(""n"", COUNTROWS('$d') - COUNTROWS(VALUES('$d'[$dc])))"
    Registrar "C" "$f[$fc] -> $d[$dc]" ((($null -eq $faltando) -or $faltando -eq 0) -and $dupl -eq 0) "linhas na tabela de origem=$linhas; chaves sem par=$([int]$faltando); chaves repetidas no lado um=$dupl"
}

# ---------- D. Propagacao de filtros: soma agrupada = total
function TestaSoma($fato, $expr, $dims) {
    $total = [double](Escalar "EVALUATE ROW(""v"", $expr)")
    foreach ($dim in $dims) {
        $grupo = Escalar "EVALUATE ROW(""v"", SUMX(SUMMARIZECOLUMNS($dim, ""x"", $expr), [x]))"
        $branco = Escalar "EVALUATE ROW(""v"", COUNTROWS(FILTER(SUMMARIZECOLUMNS($dim, ""x"", $expr), ISBLANK($dim))))"
        $dif = [math]::Abs([double]$grupo - $total)
        Registrar "D" "$fato por $dim" ($dif -lt 0.005 -and (($null -eq $branco) -or $branco -eq 0)) ("total={0}; soma dos grupos={1}; grupos em branco={2}" -f $total.ToString("N2", $inv), ([double]$grupo).ToString("N2", $inv), [int]$branco)
    }
}
$dimsCusto = @("'dCalendario'[AnoSafra]", "'dCalendario'[NomeMes]", "'dConta'[grupo]", "'dConta'[subgrupo]", "'dCentroCusto'[cod_cc]", "'dFazenda'[cod_fazenda]", "'dCultura'[cod_cultura]")
TestaSoma "fRealizado[valor]" "SUM('fRealizado'[valor])" $dimsCusto
TestaSoma "fOrcado[valor]" "SUM('fOrcado'[valor])" $dimsCusto
$dimsCampo = @("'dCalendario'[AnoSafra]", "'dTalhao'[cod_talhao]", "'dFazenda'[cod_fazenda]", "'dCultura'[cod_cultura]", "'dAtividade'[cod_atividade]")
TestaSoma "fOperacoes[litros_diesel]" "SUM('fOperacoes'[litros_diesel])" $dimsCampo
TestaSoma "fInsumos[valor]" "SUM('fInsumos'[valor])" ($dimsCampo + @("'dInsumo'[cod_insumo]"))
TestaSoma "fProducao[producao_realizada_sc]" "SUM('fProducao'[producao_realizada_sc])" @("'dCalendario'[AnoSafra]", "'dTalhao'[cod_talhao]", "'dFazenda'[cod_fazenda]", "'dCultura'[cod_cultura]")
TestaSoma "fPrecoDiesel (linhas)" "COUNTROWS('fPrecoDiesel')" @("'dCalendario'[AnoSafra]")
TestaSoma "fPremissas (linhas)" "COUNTROWS('fPremissas')" @("'dCalendario'[AnoSafra]", "'dCultura'[cod_cultura]")

# ---------- E. Conferencias de negocio
function Confere($teste, $consulta, $esperado) {
    $v = [double](Escalar $consulta)
    Registrar "E" $teste ([math]::Abs($v - $esperado) -lt 0.005) ("obtido={0}; esperado={1}" -f $v.ToString("N2", $inv), $esperado.ToString("N2", $inv))
}
Confere "Realizado safra 2024/25" "EVALUATE ROW(""v"", CALCULATE(SUM('fRealizado'[valor]), 'dCalendario'[AnoSafra] = ""2024/25""))" 110986134.24
Confere "Realizado safra 2025/26" "EVALUATE ROW(""v"", CALCULATE(SUM('fRealizado'[valor]), 'dCalendario'[AnoSafra] = ""2025/26""))" 111412524.98
Confere "Realizado safra 2026/27 (ate 30/11/2026)" "EVALUATE ROW(""v"", CALCULATE(SUM('fRealizado'[valor]), 'dCalendario'[AnoSafra] = ""2026/27""))" 39422622.00
Confere "Realizado em meses NAO fechados (deve ser zero)" "EVALUATE ROW(""v"", CALCULATE(SUM('fRealizado'[valor]), 'dCalendario'[MesFechado] = FALSE()))" 0
Confere "Realizado total" "EVALUATE ROW(""v"", SUM('fRealizado'[valor]))" 261821281.22
Confere "Soma dos valores por fazenda (inclui CORP e SEM CADASTRO) = total" "EVALUATE ROW(""v"", SUMX(VALUES('dFazenda'[cod_fazenda]), CALCULATE(SUM('fRealizado'[valor]))))" 261821281.22
Confere "Lancamentos realizados no centro SEM CADASTRO" "EVALUATE ROW(""v"", CALCULATE(COUNTROWS('fRealizado'), 'dCentroCusto'[cod_cc] = ""SEM CADASTRO""))" 13
Confere "Apontamentos no talhao SEM CADASTRO" "EVALUATE ROW(""v"", CALCULATE(COUNTROWS('fOperacoes'), 'dTalhao'[cod_talhao] = ""SEM CADASTRO""))" 9
Confere "Dias no calendario" "EVALUATE ROW(""v"", COUNTROWS('dCalendario'))" 1826
Confere "Dias de meses fechados (01/09/2022 a 30/11/2026)" "EVALUATE ROW(""v"", COUNTROWS(FILTER('dCalendario', 'dCalendario'[MesFechado])))" 1552
Confere "Primeira data do calendario = 01/09/2022" "EVALUATE ROW(""v"", INT(MIN('dCalendario'[Data])) - DATE(2022,9,1))" 0
Confere "Ultima data do calendario = 31/08/2027" "EVALUATE ROW(""v"", INT(MAX('dCalendario'[Data])) - DATE(2027,8,31))" 0

$conexao.Close(); $servidor.Disconnect()
Write-Host ""
if ($falhas -eq 0) { Write-Host "TUDO OK: modelo validado." } else { Write-Host "$falhas teste(s) FALHARAM." }
if ($SaidaMd) {
    $cab = @("| Grupo | Teste | Resultado | Detalhe |", "|---|---|---|---|")
    [IO.File]::WriteAllText($SaidaMd, (($cab + $linhasMd) -join "`n") + "`n", (New-Object Text.UTF8Encoding($false)))
}
exit $(if ($falhas -eq 0) { 0 } else { 1 })
