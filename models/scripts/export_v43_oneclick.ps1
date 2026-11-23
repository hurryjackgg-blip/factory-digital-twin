# One-click export of the v43 full-line animation GLB.
# Pure ASCII on purpose: PowerShell here-strings / non-ASCII in .ps1 break on this box.
#   .\export_v43_oneclick.ps1            -> check (0.3 s) + export (~70 s)
#   .\export_v43_oneclick.ps1 -CheckOnly -> only report whether a slow bake would be needed
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'

$repo   = 'C:\dev\chizhouxueyuan25jike2ban2'
$blender = 'D:\Blender\blender.exe'
$script = Join-Path $repo 'models\scripts\export_v43_glb.py'
$gltfDir = Join-Path $repo 'models\gltf'
$report = Join-Path $repo 'models\scripts\_export_v43_report.json'

$candidates = @()
$candidates += Get-ChildItem -LiteralPath $repo -Filter '*v43*.blend' -ErrorAction SilentlyContinue
$candidates += Get-ChildItem -LiteralPath (Join-Path $repo 'models') -Filter '*v43*.blend' -ErrorAction SilentlyContinue
# the handoff folder name contains CJK chars; resolve it with a wildcard so this
# script stays pure ASCII (PS 5.1 decodes BOM-less .ps1 as GBK and would break)
$handoff = Join-Path $repo 'models\continuous-factory-handoff'
if (Test-Path -LiteralPath $handoff) {
    Get-ChildItem -LiteralPath $handoff -Directory -Filter '01_*' -ErrorAction SilentlyContinue | ForEach-Object {
        $candidates += Get-ChildItem -LiteralPath $_.FullName -Filter '*v43*.blend' -ErrorAction SilentlyContinue
    }
}
$blend = ($candidates | Where-Object { $_ } | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
if (-not $blend) {
    $blend = (Get-ChildItem -LiteralPath (Join-Path $repo 'models') -Filter '*v4*.blend' -ErrorAction SilentlyContinue |
              Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
}
if (-not $blend) { throw "no v43 blend found under $repo" }
if (-not (Test-Path -LiteralPath $script)) { throw "export script not found: $script" }

$name = [IO.Path]::GetFileNameWithoutExtension($blend)
$out = Join-Path $gltfDir ($name + '.glb')
$tmp = Join-Path $gltfDir ('_export_tmp_' + $name + '.glb')

Write-Host "blend : $blend"
Write-Host "out   : $out"

$target = if ($CheckOnly) { (Join-Path $env:TEMP '_v43_check.glb') } else { $tmp }
$extra  = if ($CheckOnly) { ' --check-only' } else { '' }
$args = '-b "' + $blend + '" --python "' + $script + '" -- "' + $target + '"' + $extra

Write-Host "running blender (headless)..."
$sw = [Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $blender -ArgumentList $args -Wait -NoNewWindow -PassThru `
        -RedirectStandardOutput (Join-Path $env:TEMP 'v43_export.out.log') `
        -RedirectStandardError  (Join-Path $env:TEMP 'v43_export.err.log')
$sw.Stop()
Write-Host ("exit={0} wall={1:N1}s" -f $p.ExitCode, $sw.Elapsed.TotalSeconds)

if (Test-Path -LiteralPath $report) {
    $r = Get-Content -LiteralPath $report -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Host ("needs_bake_before={0}  needs_bake_after={1}  ok={2}" -f `
        @($r.needs_bake_before).Count, @($r.needs_bake_after).Count, $r.ok)
    if ($r.alignment) {
        foreach ($a in $r.alignment) {
            Write-Host ("  aligned {0} / {1}  max_dev={2}" -f $a.action, $a.data_path, $a.max_dev)
        }
    }
    if ($r.bytes) { Write-Host ("glb bytes = {0:N0}" -f $r.bytes) }
} else {
    Write-Host "no report produced - check $env:TEMP\v43_export.err.log"
}

if (-not $CheckOnly -and (Test-Path -LiteralPath $tmp)) {
    Move-Item -LiteralPath $tmp -Destination $out -Force
    $h = (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash
    Write-Host ("written: {0}" -f $out)
    Write-Host ("sha256 : {0}" -f $h)
}
