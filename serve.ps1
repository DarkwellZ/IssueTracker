<#
.SYNOPSIS
  Start de VD-issuetracker lokaal: data verversen en de pagina serveren.

.DESCRIPTION
  1. Bouwt data/data.json en dist/index.html met de Python-pipeline
     (de pipeline kopieert het bronbestand eerst naar work/ en leest alleen die kopie).
  2. Serveert dist/index.html op http://localhost:<Port>/ en opent de browser.
  3. API:  POST /api/refresh  -> pipeline opnieuw draaien, geeft de samenvatting terug.

  Bronbestand: parameter -Bron, anders omgevingsvariabele ISSUETRACKER_BRON,
  anders feedback_xlsm uit config/tracker.toml.

.EXAMPLE
  powershell.exe -ExecutionPolicy Bypass -File .\serve.ps1 -Bron "\\server\share\Hencon ENG-PRO Data feedback.xlsm"
#>
param(
    [int]$Port = 8766,
    [string]$Bron = $env:ISSUETRACKER_BRON,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
Set-Location $Root

function Get-Python {
    foreach ($c in @(@('py', '-3'), @('python'))) {
        if (Get-Command $c[0] -ErrorAction SilentlyContinue) { return ,$c }
    }
    throw 'Python niet gevonden. Installeer Python 3.11+ en voer "pip install -r requirements.txt" uit.'
}
$Py = Get-Python

function Invoke-Build {
    $pyArgs = @()
    if ($Py.Count -gt 1) { $pyArgs += $Py[1..($Py.Count - 1)] }
    $pyArgs += @('-m', 'pipeline.build')
    if ($Bron) { $pyArgs += @('--bron', $Bron) }
    $out = & $Py[0] @pyArgs 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) { throw "Build mislukt:`n$out" }
    return $out.Trim()
}

Write-Host 'Data verversen...'
Write-Host (Invoke-Build)

$Prefix = "http://localhost:$Port/"
$Listener = New-Object System.Net.HttpListener
$Listener.Prefixes.Add($Prefix)
$Listener.Start()
Write-Host "VD-issuetracker draait op $Prefix  (Ctrl+C om te stoppen)"
if (-not $NoBrowser) { Start-Process $Prefix }

function Send-Response($ctx, [int]$status, [string]$type, [byte[]]$bytes) {
    $ctx.Response.StatusCode = $status
    $ctx.Response.ContentType = $type
    $ctx.Response.Headers.Add('Cache-Control', 'no-store')
    $ctx.Response.ContentLength64 = $bytes.Length
    $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
    $ctx.Response.OutputStream.Close()
}
function Send-Json($ctx, [int]$status, $obj) {
    $json = $obj | ConvertTo-Json -Compress
    Send-Response $ctx $status 'application/json; charset=utf-8' ([Text.Encoding]::UTF8.GetBytes($json))
}

try {
    while ($Listener.IsListening) {
        # Async wachten zodat Ctrl+C blijft werken.
        $task = $Listener.GetContextAsync()
        while (-not $task.AsyncWaitHandle.WaitOne(500)) { }
        $ctx = $task.GetAwaiter().GetResult()
        $req = $ctx.Request
        try {
            switch -Regex ("$($req.HttpMethod) $($req.Url.AbsolutePath)") {
                '^GET /$|^GET /index\.html$' {
                    $file = Join-Path $Root 'dist\index.html'
                    Send-Response $ctx 200 'text/html; charset=utf-8' ([IO.File]::ReadAllBytes($file))
                    break
                }
                '^POST /api/refresh$' {
                    $summary = Invoke-Build
                    Send-Json $ctx 200 @{ ok = $true; samenvatting = $summary }
                    break
                }
                default { Send-Json $ctx 404 @{ ok = $false; fout = 'niet gevonden' } }
            }
        } catch {
            Write-Warning $_
            try { Send-Json $ctx 500 @{ ok = $false; fout = "$_" } } catch { }
        }
    }
} finally {
    $Listener.Stop()
}
