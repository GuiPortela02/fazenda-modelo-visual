<#
.SYNOPSIS
  Roda consultas DAX (só leitura) no modelo aberto no Power BI Desktop e grava os resultados num .tsv.

.DESCRIPTION
  Entrada: .tsv em UTF-8, uma consulta por linha: teste<TAB>consulta DAX (sem quebra de linha).
  Saída:   .tsv em UTF-8 com teste<TAB>linha<TAB>coluna<TAB>valor (números em cultura invariante).
  Usado pelo conferir_relatorio.py (F5). Nada é gravado no modelo.

.EXAMPLE
  .\scripts\validacao\rodar_consultas.ps1 -Entrada "$env:TEMP\consultas.tsv" -Saida "$env:TEMP\resultados.tsv"
#>
param(
    [Parameter(Mandatory = $true)][string]$Entrada,
    [Parameter(Mandatory = $true)][string]$Saida,
    [string]$PastaDesktop = "C:\Program Files\Microsoft Power BI Desktop\bin"
)
$ErrorActionPreference = "Stop"
Add-Type -Path "$PastaDesktop\Microsoft.PowerBI.AdomdClient.dll"

$arquivoPorta = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" -Recurse -Filter msmdsrv.port.txt |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $arquivoPorta) { throw "Nenhum Power BI Desktop aberto com modelo carregado." }
$porta = (Get-Content $arquivoPorta.FullName -Encoding Unicode).Trim()

$conexao = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$porta")
$conexao.Open()
$inv = [Globalization.CultureInfo]::InvariantCulture
$saidaLinhas = New-Object System.Collections.Generic.List[string]
$saidaLinhas.Add("teste`tlinha`tcoluna`tvalor")

foreach ($l in [IO.File]::ReadAllLines($Entrada, [Text.Encoding]::UTF8)) {
    if (-not $l.Trim()) { continue }
    $teste, $dax = $l -split "`t", 2
    $cmd = $conexao.CreateCommand()
    $cmd.CommandText = $dax
    $r = $cmd.ExecuteReader()
    $n = 0
    while ($r.Read()) {
        for ($i = 0; $i -lt $r.FieldCount; $i++) {
            $v = $r.GetValue($i)
            if ($v -is [DBNull] -or $null -eq $v) { $txt = "" }
            elseif ($v -is [IFormattable]) { $txt = $v.ToString($null, $inv) }
            else { $txt = [string]$v }
            $saidaLinhas.Add("$teste`t$n`t$($r.GetName($i))`t$txt")
        }
        $n++
    }
    $r.Close()
}
$conexao.Close()
[IO.File]::WriteAllLines($Saida, $saidaLinhas, (New-Object Text.UTF8Encoding($false)))
Write-Output "$($saidaLinhas.Count - 1) valores gravados em $Saida"
