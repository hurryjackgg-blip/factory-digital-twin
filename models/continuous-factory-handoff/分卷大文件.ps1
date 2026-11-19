# Re-split a restored big file into .part-NNN volumes and refresh both SHA256 manifests.
#
# Workflow after "Blender -> File -> Save As" on the main scene:
#   1) run this script            (default: the biggest *.blend under this folder, 80 MiB parts)
#   2) git add models/continuous-factory-handoff
#   3) git commit / push
#
# The joined file itself is .gitignore'd (single file over the 100 MB Gitee limit); only the
# .part-* volumes are tracked. The restore script (restore direction) is the counterpart.
#
# NOTE: keep this file ASCII-only. PowerShell 5.1 parses a BOM-less .ps1 with the ANSI codepage,
#       so any non-ASCII literal in here would be mangled. All Chinese paths are discovered at
#       runtime or come from the manifest JSON.
param(
  [string]$Source,
  [int]$PartMiB = 80,
  [switch]$NoVerify,
  [switch]$NoManifest
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$modelsDir = Split-Path -Parent $root
$repo = Split-Path -Parent $modelsDir

function Sha([string]$p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() }
function RelToModels([string]$p) { $p.Substring($modelsDir.Length + 1).Replace('\', '/') }
function RelToRoot([string]$p) { $p.Substring($root.Length + 1).Replace('\', '/') }
function ReadEntries([string]$p) {
  # ConvertFrom-Json emits the whole array as ONE object (WriteObject -NoEnumerate), so collecting
  # it with @() nests it. Assign first, then copy element by element.
  $parsed = Get-Content -LiteralPath $p -Raw -Encoding UTF8 | ConvertFrom-Json
  $list = @()
  foreach ($it in $parsed) { $list += $it }
  return , $list
}
function WriteJson([string]$p, $obj) {
  # UTF-8 **with BOM** on purpose: the restore script reads these with `Get-Content -Raw`
  # (PS 5.1 default = ANSI) and the paths inside are Chinese, so a BOM-less file turns
  # into mojibake there and the restore fails with "path not found".
  $json = ([object[]]$obj) | ConvertTo-Json -Depth 8
  $json = $json -replace '":\s+', '": '
  [IO.File]::WriteAllText($p, $json + [Environment]::NewLine, (New-Object Text.UTF8Encoding($true)))
}

# ---------------------------------------------------------------- pick the source file
if (-not $Source) {
  $src = Get-ChildItem -LiteralPath $root -Recurse -File -Filter *.blend |
         Sort-Object Length -Descending | Select-Object -First 1
  if (-not $src) { throw "no *.blend found under $root" }
  $Source = $src.FullName
}
if (-not (Test-Path -LiteralPath $Source)) { throw "missing source: $Source" }
$sourceLen = (Get-Item -LiteralPath $Source).Length
$leaf = Split-Path -Leaf $Source
$dir = Split-Path -Parent $Source
$partSize = [int64]$PartMiB * 1MB
$nParts = [int][math]::Ceiling($sourceLen / $partSize)
Write-Host ("source : {0}" -f (RelToRoot $Source))
Write-Host ("bytes  : {0}  -> {1} parts x {2} MiB" -f $sourceLen, $nParts, $PartMiB)

# ---------------------------------------------------------------- split into a temp folder
$tmpDir = Join-Path $env:TEMP ("split_" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
$buf = New-Object byte[] (4MB)
$in = [IO.File]::OpenRead($Source)
try {
  for ($i = 0; $i -lt $nParts; $i++) {
    $outPath = Join-Path $tmpDir ("{0}.part-{1:d3}" -f $leaf, ($i + 1))
    $out = [IO.File]::Create($outPath)
    try {
      [int64]$written = 0
      while ($written -lt $partSize) {
        $want = [int][math]::Min([int64]$buf.Length, ($partSize - $written))
        $read = $in.Read($buf, 0, $want)
        if ($read -le 0) { break }
        $out.Write($buf, 0, $read)
        $written += $read
      }
    } finally { $out.Dispose() }
  }
} finally { $in.Dispose() }

# ---------------------------------------------------------------- replace the old volumes
Get-ChildItem -LiteralPath $dir -File -Filter ($leaf + '.part-*') | ForEach-Object {
  Remove-Item -LiteralPath $_.FullName -Force
}
$parts = @()
for ($i = 1; $i -le $nParts; $i++) {
  $name = "{0}.part-{1:d3}" -f $leaf, $i
  $dst = Join-Path $dir $name
  Move-Item -LiteralPath (Join-Path $tmpDir $name) -Destination $dst -Force
  $parts += [pscustomobject]@{
    file   = 'models/' + (RelToModels $dst)
    bytes  = (Get-Item -LiteralPath $dst).Length
    sha256 = (Sha $dst)
  }
  Write-Host ("  {0}  {1,10} bytes  {2}" -f $name, $parts[-1].bytes, $parts[-1].sha256)
}

# ---------------------------------------------------------------- verify by re-joining
$srcHash = Sha $Source
if (-not $NoVerify) {
  $probe = Join-Path $env:TEMP ("rejoin_" + [guid]::NewGuid().ToString('N') + '.bin')
  $stream = [IO.File]::OpenWrite($probe)
  try {
    foreach ($p in $parts) {
      $bytes = [IO.File]::ReadAllBytes((Join-Path $repo $p.file))
      $stream.Write($bytes, 0, $bytes.Length)
    }
  } finally { $stream.Dispose() }
  $reHash = Sha $probe
  Remove-Item -LiteralPath $probe -Force
  if ($reHash -ne $srcHash) { throw "re-join mismatch: $reHash != $srcHash" }
  Write-Host "verify : re-joined OK ($reHash)"
} else {
  Write-Host "verify : skipped"
}

# ---------------------------------------------------------------- refresh manifests
if (-not $NoManifest) {
  $jsons = Get-ChildItem -LiteralPath $root -File -Filter '*_SHA256.json'
  $partManifest = $jsons | Where-Object {
    (Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8) -match '"parts"' } | Select-Object -First 1
  $fileManifest = $jsons | Where-Object { $partManifest -and $_.FullName -ne $partManifest.FullName } |
                  Select-Object -First 1

  if ($partManifest) {
    $entries = ReadEntries $partManifest.FullName
    $rel = RelToRoot $Source
    $entry = [pscustomobject]@{
      original = $rel
      bytes    = $sourceLen
      sha256   = $srcHash
      parts    = [object[]]$parts
    }
    $found = $false
    for ($i = 0; $i -lt $entries.Count; $i++) {
      if ($entries[$i].original -eq $rel) { $entries[$i] = $entry; $found = $true }
    }
    if (-not $found) { $entries += $entry }
    WriteJson $partManifest.FullName $entries
    Write-Host ("manifest: {0} updated ({1} entries)" -f $partManifest.Name, @($entries).Count)
  }

  if ($fileManifest) {
    $entries = ReadEntries $fileManifest.FullName
    foreach ($e in $entries) {
      $p = Join-Path $root $e.file
      if (Test-Path -LiteralPath $p) {
        $e.bytes = (Get-Item -LiteralPath $p).Length
        $e.sha256 = (Sha $p)
      } else {
        Write-Host ("  warn: listed but missing -> {0}" -f $e.file)
      }
    }
    WriteJson $fileManifest.FullName $entries
    Write-Host ("manifest: {0} refreshed ({1} entries)" -f $fileManifest.Name, @($entries).Count)
  }
}

Remove-Item -LiteralPath $tmpDir -Recurse -Force
Write-Host "DONE_SPLIT"
