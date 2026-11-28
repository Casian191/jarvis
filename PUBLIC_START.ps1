param(
    [Parameter(Mandatory=$true)][string]$Certificate,
    [Parameter(Mandatory=$true)][string]$PrivateKey
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath $Certificate -PathType Leaf)) { throw 'HTTPS-Zertifikat nicht gefunden.' }
if (-not (Test-Path -LiteralPath $PrivateKey -PathType Leaf)) { throw 'HTTPS-Schlüssel nicht gefunden.' }
$env:JARVIS_HOST = '0.0.0.0'
$env:JARVIS_PUBLIC_ACCESS = 'true'
$env:JARVIS_SSL_CERT = (Resolve-Path -LiteralPath $Certificate).Path
$env:JARVIS_SSL_KEY = (Resolve-Path -LiteralPath $PrivateKey).Path
python jarvis.py
