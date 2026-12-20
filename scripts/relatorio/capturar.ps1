param([Parameter(Mandatory=$true)][string]$Saida)
# Captura a janela principal do Power BI Desktop (mesmo em segundo plano) com PrintWindow e grava PNG.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
if (-not ("Cap.W" -as [type])) {
Add-Type @"
using System; using System.Runtime.InteropServices;
namespace Cap {
public static class W {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}}
"@
}
[Cap.W]::SetProcessDPIAware() | Out-Null
$p = Get-Process PBIDesktop | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
$h = $p.MainWindowHandle
$r = New-Object Cap.W+RECT
[Cap.W]::GetWindowRect($h, [ref]$r) | Out-Null
$w = $r.R - $r.L; $hh = $r.B - $r.T
$bmp = New-Object System.Drawing.Bitmap $w, $hh
$g = [System.Drawing.Graphics]::FromImage($bmp)
$dc = $g.GetHdc()
[Cap.W]::PrintWindow($h, $dc, 2) | Out-Null
$g.ReleaseHdc($dc); $g.Dispose()
$bmp.Save($Saida, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
"$Saida ${w}x${hh}"
