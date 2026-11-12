$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Split-Path -Parent (Split-Path -Parent $root)
$items = Get-Content -LiteralPath (Join-Path $root '分卷校验_SHA256.json') -Raw | ConvertFrom-Json
foreach ($item in $items) {
  $out = Join-Path $root $item.original
  $tmp = $out + '.restoring'
  $parent = Split-Path -Parent $out
  New-Item -ItemType Directory -Force -Path $parent | Out-Null
  if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
  $stream = [IO.File]::OpenWrite($tmp)
  try { foreach ($part in $item.parts) { $bytes=[IO.File]::ReadAllBytes((Join-Path $repo $part.file)); $stream.Write($bytes,0,$bytes.Length) } } finally { $stream.Dispose() }
  $hash=(Get-FileHash -Algorithm SHA256 -LiteralPath $tmp).Hash.ToLower()
  if ($hash -ne $item.sha256) { throw "校验失败: $($item.original)" }
  Move-Item -LiteralPath $tmp -Destination $out -Force
  Write-Host "已恢复 $($item.original)"
}
