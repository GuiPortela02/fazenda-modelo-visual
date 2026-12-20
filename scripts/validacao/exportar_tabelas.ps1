<#
.SYNOPSIS
  Exporta as tabelas do modelo aberto no Power BI Desktop para arquivos .tsv (uma por tabela),
  para o validar_f2.py comparar com o gabarito.

.DESCRIPTION
  1. Abra FazendaModelo.pbip no Power BI Desktop e deixe aberto (so este arquivo).
  2. Rode este script. Com -Atualizar ele manda o modelo recarregar as fontes antes de exportar.
  3. Rode: python scripts/validacao/validar_f2.py <pasta de saida>

  O script conversa com o motor local do Desktop (porta lida de msmdsrv.port.txt) usando as DLLs
  do proprio Desktop. Nao grava nada no modelo alem do refresh pedido.

.EXAMPLE
  .\scripts\validacao\exportar_tabelas.ps1 -Atualizar -Saida "$env:TEMP\fazenda_tsv"
#>
param(
    [string]$Saida = (Join-Path $env:TEMP "fazenda_tsv"),
    [string]$PastaDesktop = "C:\Program Files\Microsoft Power BI Desktop\bin",
    [switch]$Atualizar
)
$ErrorActionPreference = "Stop"
Add-Type -Path "$PastaDesktop\Microsoft.AnalysisServices.Server.Tabular.Json.dll" -ErrorAction SilentlyContinue
Add-Type -Path "$PastaDesktop\Microsoft.PowerBI.Tabular.dll"
Add-Type -Path "$PastaDesktop\Microsoft.PowerBI.AdomdClient.dll"

# Porta do motor local: o Desktop grava em AnalysisServicesWorkspaces\<id>\Data\msmdsrv.port.txt (UTF-16)
$arquivoPorta = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" -Recurse -Filter msmdsrv.port.txt |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $arquivoPorta) { throw "Nenhum Power BI Desktop aberto com modelo carregado." }
$porta = (Get-Content $arquivoPorta.FullName -Encoding Unicode).Trim()

$servidor = New-Object Microsoft.AnalysisServices.Tabular.Server
$servidor.Connect("localhost:$porta")
$modelo = $servidor.Databases[0].Model

if ($Atualizar) {
    $modelo.RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Full)
    [void]$modelo.SaveChanges()
    Write-Host "Modelo atualizado."
}

New-Item -ItemType Directory -Force $Saida | Out-Null
$conexao = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$porta")
$conexao.Open()
$inv = [Globalization.CultureInfo]::InvariantCulture
foreach ($tabela in ($modelo.Tables | ForEach-Object Name)) {
    $cmd = $conexao.CreateCommand()
    $cmd.CommandText = "EVALUATE '$tabela'"   # DAX apenas de consulta: nenhuma medida do modelo e usada
    $leitor = $cmd.ExecuteReader()
    $nomes = for ($i = 0; $i -lt $leitor.FieldCount; $i++) { $n = $leitor.GetName($i); if ($n -match '\[(.*)\]$') { $Matches[1] } else { $n } }
    $texto = New-Object Text.StringBuilder
    [void]$texto.AppendLine(($nomes -join "`t"))
    while ($leitor.Read()) {
        $linha = for ($i = 0; $i -lt $leitor.FieldCount; $i++) {
            $v = $leitor.GetValue($i)
            if ($v -is [DBNull] -or $null -eq $v) { '' }
            elseif ($v -is [datetime]) { $v.ToString('yyyy-MM-dd') }
            elseif ($v -is [IFormattable]) { $v.ToString($null, $inv) }
            else { ([string]$v).Replace("`t", ' ').Replace("`r", ' ').Replace("`n", ' ') }
        }
        [void]$texto.AppendLine(($linha -join "`t"))
    }
    $leitor.Close()
    [IO.File]::WriteAllText((Join-Path $Saida "$tabela.tsv"), $texto.ToString(), (New-Object Text.UTF8Encoding($false)))
    Write-Host "Exportada: $tabela"
}
$conexao.Close()
$servidor.Disconnect()
Write-Host "Pronto: $Saida"
